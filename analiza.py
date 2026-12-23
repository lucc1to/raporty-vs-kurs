"""Wszystkie liczby do raportu i aplikacji. Wynik: data/liczby.json + wydruk."""
import json, numpy as np, pandas as pd
from spolki import GRUPY
import sys
rng = np.random.default_rng(0)
z = pd.read_parquet("data/zdarzenia.parquet"); wszystkie = len(z)
DO = sys.argv[1] if len(sys.argv) > 1 else "2100"                      # analiza.py 2024-12-01 = tylko dane do tej daty
z = z[z.t0 < DO] if DO < "2100" else z
z = z[(z.faza != "w trakcie") & z.c1.notna() & z.p61.notna()].reset_index(drop=True)
z["dzien"] = z.t0.dt.normalize(); z["rok"] = z.t0.dt.year
L = {"n_wszystkie": wszystkie, "n": len(z), "spolek": z.ticker.nunique(), "od": str(z.t0.min().date()), "do": str(z.t0.max().date())}
MIN = [1, 2, 5, 10, 15, 30, 60]

def koszt(k):
    """Połowa spreadu przy wejściu albo wyjściu k minut po publikacji (poza sesją). Mediana z arXiv:2601.08962:
    0,60% w chwili publikacji -> 0,30% po 10-20 min. W zwykłej sesji 0,084% średnio."""
    return np.interp(k, [5, 15], [0.0030, 0.0015])
K_SESJA = 0.00042

def stat(x, d):
    """Średnia, t z błędem grupowanym po dniu (raporty z tego samego dnia nie są niezależne), % na plusie."""
    m = np.isfinite(x); x, d = x[m], np.asarray(d)[m]; n = len(x)
    if n < 8: return dict(n=n, sr=None, t=None, plus=None, med=None)
    e = x - x.mean(); se = np.sqrt((pd.Series(e).groupby(d).sum() ** 2).sum()) / n
    return dict(n=n, sr=round(x.mean() * 100, 3), t=round(x.mean() / se, 2), plus=round((x > 0).mean() * 100, 1), med=round(np.median(x) * 100, 3))

def zwrot(z, k, wyj, strona=None):
    """Sygnał: znak ruchu do minuty k. Wejście minutę później. Wyjście: '60','o1','c1','c5','c20'. Zwraca (brutto, netto)."""
    s = np.sign(z[f"p{k}"]) if strona is None else strona
    w = "x60" if wyj == "60" else wyj
    r = (z[w] - z[f"e{k}"]).where(z[f"cz{k}"] <= 30)                   # czekam na płynność najwyżej pół godziny
    if wyj == "60": r = r.where(z.cx60 > k + z[f"cz{k}"])
    if wyj in ("c5", "c20"): r = r - (z["s" + w] - z[f"s{k+1}"])       # na dłużej odejmuję ruch całego rynku
    r = (s * r).where(s != 0)
    return r.to_numpy(), (r - koszt(k + 1) - (koszt(61) if wyj == "60" else K_SESJA)).to_numpy()

pokaz = lambda t, d: print(f"\n=== {t}\n", pd.DataFrame(d).to_string())

# 1. Jak duża reakcja
def wielk(g): return dict(n=len(g), min1=g.p1.abs().median() * 100, godz=g.p60.abs().median() * 100, zamk=g.c1.abs().median() * 100,
                          pow3=(g.c1.abs() > .03).mean() * 100, pow10=(g.c1.abs() > .10).mean() * 100, gora=(g.c1 > 0).mean() * 100, sr=g.c1.mean() * 100)
L["wielkosc"] = {"wszystkie": wielk(z), **{g: wielk(z[z.grupa == g]) for g in GRUPY}}; pokaz("Wielkość reakcji [%]", L["wielkosc"])

# 2. Czy dobre wyniki = wzrost?
e = z[z.nies.notna()]; b = e[e.eps > e.eps_prog]; x = e[e.eps < e.eps_prog]
L["eps"] = dict(pobite=len(b) / len(e) * 100, pobite_spadek=(b.c1 < 0).mean() * 100, pudlo_wzrost=(x.c1 > 0).mean() * 100, sr_pobite=b.c1.mean() * 100, sr_pudlo=x.c1.mean() * 100,
                korel=e.nies.clip(-50, 50).corr(e.c1, method="spearman"), n_b=len(b), n_x=len(x))
kw = pd.qcut(e.groupby("rok").nies.rank(pct=True), 5, labels=False)
L["eps"]["kwintyle"] = [dict(q=int(q) + 1, nies=g.nies.median(), c1=g.c1.mean() * 100, gora=(g.c1 > 0).mean() * 100, n=len(g)) for q, g in e.groupby(kw)]
w = pd.read_parquet("data/wyniki.parquet"); F = {}
for m in ("przychod", "zysk", "koszty"):
    q = w[w.miara == m].sort_values("end")[["ticker", "end", "rr"]].rename(columns={"end": "kw_" + m, "rr": "rr_" + m})
    z = pd.merge_asof(z.sort_values("dzien"), q.astype({"kw_" + m: z.dzien.dtype}), left_on="dzien", right_on="kw_" + m, by="ticker", tolerance=pd.Timedelta("80D"))
    # przyspieszenie: wzrost rok do roku minus wzrost sprzed kwartału
    z["prz_" + m] = z["rr_" + m] - z.sort_values("dzien").groupby("ticker")["rr_" + m].shift(1)
z = z.sort_values(["t0", "ticker"]).reset_index(drop=True)
z["marza"] = z.rr_przychod.clip(-1, 3) - z.rr_koszty.clip(-1, 3)
from scipy.stats import spearmanr
for n, k in {"Zysk na akcję vs prognoza analityków": "nies", "Przychody rok do roku": "rr_przychod", "Przyspieszenie przychodów": "prz_przychod", "Zysk netto rok do roku": "rr_zysk",
             "Koszty rok do roku": "rr_koszty", "Przychody rosną szybciej niż koszty": "marza"}.items():
    q = z[z[k].notna()]; r = spearmanr(q[k], q.c1); g = q[k] > q[k].quantile(.8); d = q[k] < q[k].quantile(.2)
    F[n] = dict(n=len(q), korel=round(r.statistic, 3), p=round(r.pvalue, 5), wyjasnia=round(r.statistic ** 2 * 100, 1), gora=round((q[g].c1 > 0).mean() * 100, 1), dol=round((q[d].c1 > 0).mean() * 100, 1),
                sr_g=round(q[g].c1.mean() * 100, 2), sr_d=round(q[d].c1.mean() * 100, 2))
L["fundamenty"] = F; pokaz("Co tłumaczy reakcję", F); print({k: v for k, v in L["eps"].items() if k != "kwintyle"}); print(pd.DataFrame(L["eps"]["kwintyle"]))

# 3. Szybkość: ile z ruchu do otwarcia / zamknięcia jest już w cenie po k minutach
def szyb(g, cel="o"):
    s = np.sign(g[cel]); den = g[cel].abs().sum()
    return [dict(k=k, udzial=round((s * g[f"p{k}"]).sum() / den * 100, 1), zgodny=round((np.sign(g[f"p{k}"]) == np.sign(g["c1"])).mean() * 100, 1)) for k in [1, 2, 3, 5, 10, 15, 30, 60]]
# "przed" sesją: cel = zamknięcie, bo otwarcie bywa po kilku minutach
L["szybkosc"] = {"po": szyb(z[z.faza == "po"]), "po_c1": szyb(z[z.faza == "po"], "c1"), "przed": szyb(z[z.faza == "przed"], "c1"), "wszystkie_c1": szyb(z, "c1"),
                 "bigtech": szyb(z[(z.grupa == "bigtech")], "c1"), "lata": {int(y): szyb(g, "c1")[:4] for y, g in z.groupby("rok")}}
pokaz("Szybkość, po sesji, cel: otwarcie", L["szybkosc"]["po"]); pokaz("wszystkie, cel: zamknięcie", L["szybkosc"]["wszystkie_c1"])

# 4. Siatka strategii "jadę za ruchem"
WYJ = ["60", "o1", "c1", "c5", "c20"]; siatka = []
for gr in ["wszystkie", *GRUPY]:
    g = z if gr == "wszystkie" else z[z.grupa == gr]
    for k in MIN:
        for wy in WYJ:
            if wy == "60" and k == 60: continue
            br, ne = zwrot(g, k, wy)
            for prog in (0, .03, .05):
                m = (g[f"p{k}"].abs() >= prog).to_numpy()
                a, bb = stat(br[m], g.dzien[m]), stat(ne[m], g.dzien[m])
                siatka.append(dict(gr=gr, k=k, wyj=wy, prog=prog, n=a["n"], brutto=a["sr"], t=a["t"], netto=bb["sr"], t_netto=bb["t"], plus=bb["plus"], med=bb["med"]))
S = pd.DataFrame(siatka); S.to_csv("data/siatka_strategii.csv", index=False)
pokaz("Jadę za ruchem: wszystkie spółki, bez progu", S[(S.gr == "wszystkie") & (S.prog == 0)].drop(columns=["gr", "prog"]))
pokaz("Najlepsze 12 po kosztach (n>=100)", S[S.n >= 100].sort_values("t_netto", ascending=False).head(12)); pokaz("Najgorsze 6", S[S.n >= 100].sort_values("t").head(6))
L["siatka"] = S[(S.prog == 0)].to_dict("records"); ok = S[S.n >= 100]
# czy najlepsza jest lepsza od najlepszej z LOSOWYCH? (odwracam znaki całymi dniami)
wyn, mac = [], []
for r in ok.itertuples():
    g = (np.ones(len(z), bool) if r.gr == "wszystkie" else (z.grupa == r.gr).to_numpy())
    m = g & (z[f"p{r.k}"].abs() >= r.prog).to_numpy(); v = zwrot(z, r.k, r.wyj)[0].copy(); v[~m] = np.nan; mac.append(v)
X = np.array(mac); kod = z.dzien.astype("category").cat.codes.to_numpy(); G = kod.max() + 1
mask = np.isfinite(X); X0 = np.where(mask, X, 0); n = mask.sum(1)
SG = np.zeros((len(X), G)); np.add.at(SG.T, kod, X0.T)                 # suma zwrotów w każdym dniu
t_z = lambda sg: sg.sum(1) / np.sqrt((sg ** 2).sum(1))
t_obs = t_z(SG); mx = np.array([t_z(SG * rng.choice([-1, 1], G)).max() for _ in range(3000)])
L["wielokrotne"] = dict(wariantow=len(X), najlepsze_t=float(t_obs.max()), losowe_med=float(np.median(mx)), losowe_95=float(np.quantile(mx, .95)), p=float((mx >= t_obs.max()).mean()), ktory=ok.iloc[int(t_obs.argmax())].to_dict(),
                        dodatnich_netto=int((ok.netto > 0).sum()), istotnych_netto=int((ok.t_netto > 2).sum()))
print("\nTest losowych znaków (brutto):", L["wielokrotne"])

# 5. Kup na dobrym wyniku / shortuj na złym (dokładnie pomysł z pytania)
L["pomysl"] = {}
for k in (1, 2, 5, 15):
    st = np.sign(z.eps - z.eps_prog)
    for wy in ("60", "o1", "c1"):
        a, bb = zwrot(z, k, wy, st); L["pomysl"][f"{k}->{wy}"] = dict(brutto=stat(a, z.dzien), netto=stat(bb, z.dzien))
print("\nKupuję po pobitej prognozie:", {k: (v["brutto"]["sr"], v["brutto"]["t"], v["netto"]["sr"], v["netto"]["plus"]) for k, v in L["pomysl"].items()})

# 6. Spółka po spółce + test na niewidzianych latach
polowa = pd.Timestamp("2022-09-01"); fir = []
br, ne = zwrot(z, 2, "c1"); z["_b"], z["_n"] = br, ne; z["_60"] = zwrot(z, 2, "60")[1]
for t, g in z.groupby("ticker"):
    a, c = stat(g._n.to_numpy(), g.dzien), stat(g._b.to_numpy(), g.dzien)
    g1, g2 = g[g.t0 < polowa], g[g.t0 >= polowa]
    fir.append(dict(t=t, gr=g.grupa.iloc[0], n=len(g), ruch=g.c1.abs().median() * 100, ruch1=g.p1.abs().median() * 100, gora=(g.c1 > 0).mean() * 100, trzymanie=g.c1.mean() * 100, t_trz=stat(g.c1.to_numpy(), g.dzien)["t"], netto=a["sr"], t_n=a["t"], plus=a["plus"],
                    n1=g1._n.mean() * 100, n2=g2._n.mean() * 100, godz=g.t0.dt.strftime("%H:%M").mode()[0], faza=g.faza.mode()[0], plyn=float(g.plyn2.median()), pobite=(g.eps > g.eps_prog).mean() * 100))
F = pd.DataFrame(fir); F.to_csv("data/spolki.csv", index=False); L["spolki"] = F.round(3).to_dict("records")
top = F.sort_values("n1", ascending=False).head(10); dol = F.sort_values("n1").head(10); r = spearmanr(F.n1, F.n2, nan_policy='omit')
L["poza_proba"] = dict(podzial=str(polowa.date()), top=top[["t", "n1", "n2"]].round(2).to_dict("records"), top_1=top.n1.mean(), top_2=top.n2.mean(), reszta_2=F.n2.mean(), dol_2=dol.n2.mean(), korel=r.statistic, p=r.pvalue,
                       istotnych=int((F.t_n > 1.96).sum()), minus=int((F.t_n < -1.96).sum()), oczek=round(len(F) * .025, 1))
pokaz("Spółki: najlepsze", F.sort_values("t_n", ascending=False).head(12).round(2)); pokaz("najgorsze", F.sort_values("t_n").head(8).round(2)); print(L["poza_proba"])
t1 = stat(z[z.ticker.isin(top.t) & (z.t0 >= polowa)]._n.to_numpy(), z[z.ticker.isin(top.t) & (z.t0 >= polowa)].dzien); L["poza_proba"]["top_2_stat"] = t1; print("top10 w drugiej połowie:", t1)

# 7. Czy ktoś wie wcześniej? Bez raportów, gdzie T0 ustawił "zegar": tam publikacja bywała przed stałą godziną i udawała przeciek
P = {}; zp = z[z.metoda != "zegar"]
for k in (5, 30, 60):
    q = zp[zp[f"norm{k}"] > 0]; sg = np.sign(q[f"przed{k}"]) * np.sign(q.p60); sg = sg[sg != 0]; kr = q[f"obr{k}"] / q[f"norm{k}"].clip(lower=1e4)
    duze = q[kr > kr.quantile(.9)]; s2 = np.sign(duze[f"przed{k}"]) * np.sign(duze.p60); s2 = s2[s2 != 0]
    ruch = q[q[f"przed{k}"].abs() > q[f"przed{k}"].abs().quantile(.9)]; s3 = np.sign(ruch[f"przed{k}"]) * np.sign(ruch.p60); s3 = s3[s3 != 0]
    se = lambda s: stat((s > 0).astype(float).to_numpy() - .5, q.dzien.loc[s.index])
    P[k] = dict(n=len(sg), trafnosc=(sg > 0).mean() * 100, t=se(sg)["t"], traf_obrot=(s2 > 0).mean() * 100, t_obr=se(s2)["t"], n_obr=len(s2), traf_ruch=(s3 > 0).mean() * 100, t_ruch=se(s3)["t"], krotnosc=kr.median(), placebo=q[f"plac{k}"].median(),
                med_mln=q[f"obr{k}"].median() / 1e6, max_mld=q[f"obr{k}"].max() / 1e9, pow1mld=int((q[f"obr{k}"] > 1e9).sum()), pow10mld=int((q[f"obr{k}"] > 1e10).sum()), korel=spearmanr(q[f"przed{k}"], q.p60).statistic)
s5 = np.sign(zp.dzien5) * np.sign(zp.p60); s5 = s5[s5 != 0]; P["5dni"] = dict(trafnosc=(s5 > 0).mean() * 100)
L["przed"] = P; pokaz("PRZED raportem", {k: P[k] for k in (5, 30, 60)}); print(P["5dni"])
q = zp[zp.t0.dt.hour * 60 + zp.t0.dt.minute >= 16 * 60 + 5]; q = q[q.faza == "po"]      # publikacja min. 5 minut po zamknięciu: czyste okno bez aukcji
sg = np.sign(q.przed5) * np.sign(q.p60); sg = sg[sg != 0]
L["przed_czyste"] = dict(n=len(q), trafnosc=(sg > 0).mean() * 100, t=stat((sg > 0).astype(float).to_numpy() - .5, q.dzien.loc[sg.index])["t"], med_mln=q.obr5.median() / 1e6, max_mln=q.obr5.max() / 1e6, norm_mln=q.norm5.median() / 1e6); print("czyste okno:", L["przed_czyste"])
c = z.assign(kr=z.obr5 / z.norm5.clip(lower=1e4)).sort_values("obr5", ascending=False)[["ticker", "t0", "obr5", "norm5", "kr", "przed5", "p1", "p60"]].head(12); L["najw_obrot"] = c.assign(t0=c.t0.astype(str)).to_dict("records"); pokaz("Największy obrót w 5 min przed", c)
r2 = zp[(zp.przed5.abs() > .02) & (zp.obr5 > 1e6)]; L["duzy_ruch_przed"] = dict(n=len(r2), zgodnych=int((np.sign(r2.przed5) == np.sign(r2.p60)).sum()))
c = zp[(zp.przed5.abs() > .02) & (zp.obr5 > 1e6)].sort_values("przed5", key=abs, ascending=False)[["ticker", "t0", "sec", "przed5", "obr5", "norm5", "p1", "p60", "metoda"]].head(15); L["podejrzane"] = c.assign(t0=c.t0.astype(str), sec=c.sec.astype(str)).to_dict("records"); pokaz("Największe ruchy w 5 min PRZED", c)

# 8. Płynność: ile dało się realnie wpakować
L["plyn"] = {g: {k: z[z.grupa == g][f"plyn{k}"].median() / 1e6 for k in (1, 2, 5, 15, 60)} for g in GRUPY}; pokaz("Obrót w minucie [mln $]", L["plyn"])

# 9. Kopiowanie "mądrych": ETF-y, które robią to za Ciebie
d = pd.read_parquet("data/dzienne.parquet"); L["kopiuj"] = {}
for t, o in {"GURU": "2019-01-02", "GVIP": "2019-01-02", "BRK-B": "2019-01-02", "NANC": "2023-02-08", "GOP": "2023-02-08"}.items():
    q = d.loc[o:, [t, "SPY"]].dropna(); lat = (q.index[-1] - q.index[0]).days / 365.25; r = q.iloc[-1] / q.iloc[0]
    L["kopiuj"][t] = dict(od=str(q.index[0].date()), do=str(q.index[-1].date()), rocznie=(r[t] ** (1 / lat) - 1) * 100, spy=(r.SPY ** (1 / lat) - 1) * 100, razem=(r[t] - 1) * 100, spy_razem=(r.SPY - 1) * 100)
pokaz("Kopiowanie", L["kopiuj"])
# 10. Wejście dopiero rano o 9:31 w stronę luki
def rano(g, prog, wy):
    g = g[(g.o.abs() >= prog) & g.o1.notna() & (g.o != 0)]
    r = (np.sign(g.o) * (g[wy] - g.o1 - ((g["s" + wy] - g.so1) if wy != "c1" else 0))).to_numpy()
    return dict(brutto=stat(r, g.dzien), netto=stat(r - 2 * K_SESJA, g.dzien))
L["rano"] = {f"{int(p*100)}->{w}": rano(z, p, w) for p in (0, .03, .05) for w in ("c1", "c5", "c20")}
pokaz("Wejście o 9:31 w stronę luki", {k: dict(n=v["brutto"]["n"], b=v["brutto"]["sr"], t=v["brutto"]["t"], ne=v["netto"]["sr"], t_n=v["netto"]["t"], plus=v["netto"]["plus"]) for k, v in L["rano"].items()})

# 11. REGUŁA ZAMROŻONA (REGULA.md): 10 min, ruch >= 3%, w tę samą stronę. Dane od 2024-12-01 nie brały udziału w jej wyborze.
C = "2024-12-01"; zz = pd.read_parquet("data/zdarzenia_nazywo.parquet"); zz = zz[(zz.faza != "w trakcie") & zz.c1.notna() & zz.p61.notna()].reset_index(drop=True); zz["dzien"] = zz.t0.dt.normalize()
def regula(z, m):
    g = z[m & (z.p10.abs() >= .03)]; o = {}
    for wy in ("60", "c1", "c5", "c20"):
        b, n = zwrot(g, 10, wy); o[wy] = dict(brutto=stat(b, g.dzien), netto=stat(n, g.dzien))
    return o
def ci(z, m, wy="c1"):
    g = z[m & (z.p10.abs() >= .03)]; x = zwrot(g, 10, wy); f = np.isfinite(x[0]); d = g.dzien[f].astype("category").cat.codes.to_numpy(); o = []
    for v in x:                                                        # bootstrap całymi dniami
        v = v[f]; s, c = np.bincount(d, v), np.bincount(d); j = rng.integers(0, len(c), (5000, len(c))); b = s[j].sum(1) / c[j].sum(1) * 100
        o.append([round(q, 2) for q in np.quantile(b, [.025, .975])])
    return dict(brutto=o[0], netto=o[1])
L["regula_ci"] = dict(probka=ci(z, z.t0 < C), nowe=ci(z, z.t0 >= C), nowe_c5=ci(z, z.t0 >= C, "c5")); print("95% przedziały:", L["regula_ci"])
pol = lambda m: {g: dict(stare=regula(z, m & (z.grupa == g) & (z.t0 < C))["c1"]["brutto"], nowe=regula(z, m & (z.grupa == g) & (z.t0 >= C))["c1"]["brutto"]) for g in GRUPY}
L["regula_grupy2"] = pol(z.t0 > "2000"); pokaz("Reguła w grupach, stare vs nowe [brutto]", {g: dict(n1=v["stare"]["n"], sr1=v["stare"]["sr"], n2=v["nowe"]["n"], sr2=v["nowe"]["sr"], t2=v["nowe"]["t"]) for g, v in L["regula_grupy2"].items()})
L["regula"] = dict(probka=regula(z, z.t0 < C), nowe=regula(z, z.t0 >= C), nowe_nazywo=regula(zz, zz.t0 >= C), probka_nazywo=regula(zz, zz.t0 < C), calosc=regula(z, z.t0 > "2000"),
                   grupy={g: regula(z, z.grupa == g)["c1"] for g in GRUPY}, grupy_c5={g: regula(z, z.grupa == g)["c5"] for g in GRUPY}, lata={int(y): regula(z, z.rok == y)["c1"] for y in sorted(z.rok.unique())}, gora=regula(z, z.p10 > 0)["c1"], dol=regula(z, z.p10 < 0)["c1"])
for n in ("probka", "nowe", "nowe_nazywo"): pokaz("REGUŁA " + n, {w: dict(n=v["brutto"]["n"], b=v["brutto"]["sr"], t=v["brutto"]["t"], ne=v["netto"]["sr"], t_n=v["netto"]["t"], plus=v["netto"]["plus"], med=v["netto"]["med"]) for w, v in L["regula"][n].items()})
for n in ("grupy", "lata"): pokaz("Reguła c1: " + n, {w: dict(n=v["brutto"]["n"], b=v["brutto"]["sr"], ne=v["netto"]["sr"], t_n=v["netto"]["t"], plus=v["netto"]["plus"]) for w, v in L["regula"][n].items()})
print("góra", L["regula"]["gora"], "\ndół", L["regula"]["dol"])
L["rok"] = {int(y): dict(n=len(g), brutto=stat(g._b.to_numpy(), g.dzien), netto=stat(g._n.to_numpy(), g.dzien), ruch=g.c1.abs().median() * 100) for y, g in z.groupby("rok")}; pokaz("Rok po roku (sygnał 2 min -> zamknięcie)", {y: dict(n=v["n"], b=v["brutto"]["sr"], tb=v["brutto"]["t"], ne=v["netto"]["sr"]) for y, v in L["rok"].items()})
z.drop(columns=["_b", "_n", "_60"]).to_parquet("data/zdarzenia_plus.parquet")
json.dump(L, open("data/liczby.json", "w"), default=lambda o: None if pd.isna(o) else float(o) if isinstance(o, (np.floating, np.integer)) else str(o), ensure_ascii=False, indent=1)
