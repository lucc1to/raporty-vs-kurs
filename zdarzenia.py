"""Dla każdego raportu: minuta publikacji (T0), cena przed, ścieżka po, wolumen przed. Wynik: data/zdarzenia.parquet

Oś czasu: p1 = cena po zamknięciu minuty, w której wyszedł raport (0-60 s po publikacji), p2 = minuta później itd.
P0 = ostatnia transakcja z minuty PRZED publikacją. Zwroty logarytmiczne względem P0."""
import sys, numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor
from spolki import SPOLKI, GRUPA
from wspolne import siatka, M

MIN = [1, 2, 3, 4, 5, 6, 10, 11, 15, 16, 30, 31, 60, 61, 120, 121]   # minuty po publikacji
SES = {"o": 330, "o1": 331, "o5": 335, "o30": 360, "o60": 390, "o61": 391, "o120": 450}   # minuty zwykłej sesji
OTW, ZAM = 330, 720                                                    # 9:30 i 16:00 na osi od 4:00
NAZYWO = "nazywo" in sys.argv                                         # T0 bez zaglądania w przyszłość: pierwszy ruch >= 1%
SCIEZKA = (-60, 181)                                                   # minuty do wykresów

def t0(P, V, i, lb, ub, udzial=0.35):
    """Pierwsza minuta w [lb, ub], w której naraz skacze kurs (>= 35% największego skoku w oknie) i obrót.
    Kierunek skoku nie gra roli. Zwraca indeks albo None."""
    a = np.arange(i * M + lb, i * M + ub + 1)
    D = P * V
    norma = np.mean([D[a - k * M] for k in range(1, 11)], 0)
    r = np.abs(np.log(P[a] / P[a - 1]))
    aukcja = np.isin(a % M, (ZAM, ZAM + 1, ZAM + 2))                  # tu norma to aukcja zamknięcia, nie da się jej przebić
    ok = (D[a] > 1e5) & ((D[a] > 5 * norma) | aukcja)
    if not ok.any(): return None
    prog = 0.01 if NAZYWO else max(0.0025, udzial * r[ok].max())
    h = np.where(ok & (r >= prog))[0]
    return a[h[0]] if len(h) else None

def spolka(t):
    dni, P, V = siatka(t); sdni, SP, _ = siatka("SPY")
    adj = pd.read_parquet("data/dzienne.parquet"); adj.index = pd.DatetimeIndex(adj.index).normalize()
    e = pd.read_parquet("data/eps.parquet"); s = pd.read_parquet("data/sec_8k.parquet")
    e = e[(e.ticker == t) & e.reported_eps.notna()].copy(); e["y"] = e.earnings_date.dt.tz_convert("America/New_York")
    e = e[(e.y >= "2019-01-01") & (e.y < dni[-1].tz_localize("America/New_York"))].drop_duplicates("y"); s = s[s.ticker == t]
    D = P * V; out, sc, kand = [], [], []
    for r in e.itertuples():
        dt = (s.sec_ny - r.y).dt.total_seconds() / 60
        sec = s.sec_ny.iloc[dt.abs().argmin()] if len(dt) and dt.abs().min() < 36 * 60 else None
        y = r.y
        if sec is not None and (sec < y): y = sec.floor("h")           # Yahoo czasem zaokrągla w górę
        lb = y.hour * 60 + y.minute - 240
        if lb >= ZAM - 60 and lb < ZAM: lb = ZAM                        # "15:xx" to w praktyce po zamknięciu
        ten_sam = sec is not None and sec.date() == y.date()
        ub = min(sec.hour * 60 + sec.minute - 240 + 3 if ten_sam else 10**9, lb + 119, M - 5)
        i = dni.get_indexer([pd.Timestamp(y.date())])[0]
        if i < 12 or i + 1 >= len(dni) or lb < 0 or ub < lb: continue
        z = t0(P, V, i, lb, min(lb + 119, M - 5) if NAZYWO else ub); metoda = "skok"
        if z is None and NAZYWO: continue
        if z is None:
            if not ten_sam: continue
            z = i * M + sec.hour * 60 + sec.minute - 240; metoda = "sec"
            if not i * M <= z < (i + 1) * M - 5: continue
        kand.append([r, sec, i, z, metoda, lb, ub])
    # Spółki publikują jak w zegarku. Skok daleko od stałej godziny to zwykle cudzy raport albo plotka,
    # więc jeśli o stałej godzinie też coś drgnęło, za publikację uznaję stałą godzinę (wcześniejszy ruch zostaje w "przed").
    zeg = pd.Series([k[3] % M for k in kand]); moda = int(zeg.mode()[0]) if len(zeg) else 0
    if not NAZYWO and len(zeg) and (abs(zeg - moda) <= 1).mean() >= 0.5:
        for k in kand:
            if abs(k[3] % M - moda) > 1 and k[5] <= moda <= k[6]:
                n = t0(P, V, k[2], moda - 1 if moda - 1 >= k[5] else moda, min(moda + 1, k[6]), 0)
                if n is not None: k[3], k[4] = n, "zegar"
    for r, sec, i, z, metoda, lb, ub in kand:
        m = z - i * M; faza = "przed" if m < OTW else "po" if m >= ZAM - 1 else "w trakcie"
        p0 = P[z - 1]
        g = i if faza != "po" else i + 1                                # pierwsza zwykła sesja po raporcie
        w = dict(ticker=t, grupa=GRUPA[t], t0=dni[i] + pd.Timedelta(minutes=int(m) + 240), faza=faza, metoda=metoda, p0=p0,
                 sec=sec.tz_localize(None) if sec is not None else pd.NaT, eps_prog=r.eps_estimate, eps=r.reported_eps, nies=r.surpriseproc)
        j = sdni.get_indexer([dni[i], dni[g]]); s0 = SP[j[0] * M + m - 1] if j[0] >= 0 else np.nan
        for k in MIN:
            if m + k - 1 < M: w[f"p{k}"] = np.log(P[z + k - 1] / p0); w[f"s{k}"] = np.log(SP[j[0] * M + m + k - 2 + 0] / s0)
        for n, q in {**SES, "c1": ZAM - 1}.items():
            if g * M + q > z: w[n] = np.log(P[g * M + q] / p0); w["s" + n] = np.log(SP[j[1] * M + q] / s0)
        a = adj.index.get_indexer([dni[g]])[0]
        for h in (2, 5, 20):                                            # dalej liczę na kursach skorygowanych o splity
            if adj[t].notna().sum() > 200 and a >= 0 and a + h - 1 < len(adj):
                w[f"c{h}"] = w["c1"] + np.log(adj[t].iloc[a + h - 1] / adj[t].iloc[a])
                w[f"sc{h}"] = w["sc1"] + np.log(adj["SPY"].iloc[a + h - 1] / adj["SPY"].iloc[a])
        # Cena, po której NAPRAWDĘ dało się kupić: pierwsza minuta od T0+k z obrotem >= 100 tys. $ (nie martwa cena sprzed godziny)
        for k in (1, 2, 5, 10, 15, 30, 60):
            a = np.arange(z + k, min(z + k + 180, g * M + ZAM - 30)); h = a[D[a] >= 1e5]
            if len(h): w[f"e{k}"] = np.log(P[h[0]] / p0); w[f"cz{k}"] = int(h[0] - z - k); w[f"ed{k}"] = D[h[0]]
        a = np.arange(z + 60, min(z + 240, g * M + ZAM)); h = a[D[a] >= 1e5]
        if len(h): w["x60"] = np.log(P[h[0]] / p0); w["cx60"] = int(h[0] - z)
        # PRZED raportem: ruch i obrót w porównaniu z tą samą porą dnia z 10 poprzednich sesji
        for k in (5, 30, 60):
            x = np.arange(z - k, z)
            if z - k - 1 < 11 * M: continue
            w[f"przed{k}"] = np.log(P[z - 1] / P[z - k - 1]); w[f"obr{k}"] = D[x].sum()
            pop = np.array([D[x - q * M].sum() for q in range(1, 11)]); w[f"norm{k}"] = np.median(pop)
            w[f"plac{k}"] = pop[0] / max(np.median(pop[1:]), 1)         # placebo: dzień wcześniej o tej samej porze
        w["dzien5"] = np.log(p0 / P[(i - 5) * M + m - 1])
        for k in (1, 2, 5, 15, 60): w[f"plyn{k}"] = D[z + k - 1] if m + k - 1 < M else np.nan
        w["obr_dzien"] = np.median([D[(i - q) * M:(i - q + 1) * M].sum() for q in range(1, 11)])
        a = np.arange(z + SCIEZKA[0], z + SCIEZKA[1]); 
        sc.append(dict(ticker=t, t0=w["t0"], r=np.log(P[a] / p0).astype("float32"), d=D[a].astype("float32"),
                       n=np.mean([D[a - q * M] for q in range(1, 11)], 0).astype("float32"), minuta=(a % M).astype("int16")))
        out.append(w)
    return out, sc

if __name__ == "__main__":
    with ProcessPoolExecutor(6) as ex: wyn = list(ex.map(spolka, SPOLKI))
    z = pd.DataFrame([w for o, _ in wyn for w in o]).sort_values(["t0", "ticker"]).reset_index(drop=True)
    if NAZYWO: z.to_parquet("data/zdarzenia_nazywo.parquet"); print("na żywo:", len(z)); raise SystemExit
    z.to_parquet("data/zdarzenia.parquet"); pd.DataFrame([w for _, o in wyn for w in o]).to_parquet("data/sciezki.parquet")
    print(len(z), "raportów,", z.ticker.nunique(), "spółek,", z.t0.min(), "->", z.t0.max())
    print(z.metoda.value_counts().to_dict(), z.faza.value_counts().to_dict())
