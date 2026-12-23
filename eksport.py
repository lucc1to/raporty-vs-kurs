"""Pakuje wyniki do aplikacji: aplikacja/dane.js (działa też z dysku, bez serwera)."""
import json, os, numpy as np, pandas as pd
from spolki import GRUPY, SPOLKI, GRUPA
from wspolne import siatka, M
z = pd.read_parquet("data/zdarzenia_plus.parquet").sort_values(["t0", "ticker"]).reset_index(drop=True); L = json.load(open("data/liczby.json"))
s = pd.read_parquet("data/sciezki.parquet"); s["k"] = s.ticker + s.t0.astype(str); s = s.set_index("k")
bp = lambda x: [None if pd.isna(v) else int(round(v * 1e4)) for v in x]
b1 = lambda x: [None if pd.isna(v) else round(float(v) * 1e4, 2) for v in x]      # dokładniej, żeby próg 3% wypadał tak samo jak w analizie
K = [1, 2, 5, 10, 15, 30, 60]; OS = list(range(-30, 61)) + list(range(65, 121, 5)); ix = [o + 60 for o in OS]
kl = (z.ticker + z.t0.astype(str)); sc = s.loc[kl]
ev = dict(s=[SPOLKI.index(t) for t in z.ticker], d=z.t0.dt.strftime("%Y-%m-%d %H:%M").tolist(), f=[int(f == "po") for f in z.faza], zn=[int(np.sign(a - b)) if pd.notna(a) and pd.notna(b) else 0 for a, b in zip(z.eps, z.eps_prog)], eps=z.eps.round(2).where(z.eps.notna(), None).tolist(), pr=z.eps_prog.round(2).where(z.eps_prog.notna(), None).tolist(),
          p=[b1(r) for r in z[[f"p{k}" for k in K]].to_numpy()], e=[b1(r) for r in z[[f"e{k}" for k in K]].to_numpy()], cz=[[None if pd.isna(v) else int(v) for v in r] for r in z[[f"cz{k}" for k in K]].to_numpy()],
          h=[b1(r) for r in z[[f"s{k+1}" for k in K]].to_numpy()], x=b1(z.x60), cx=[None if pd.isna(v) else int(v) for v in z.cx60], o=b1(z.o), o1=b1(z.o1), so1=b1(z.so1), c1=b1(z.c1), c5=b1(z.c5), c20=b1(z.c20), s5=b1(z.sc5), s20=b1(z.sc20),
          tor=[bp(r[ix]) for r in sc.r], wol=[[int(round(v / 1e3)) for v in r[ix[:91]]] for r in sc.d], p0=z.p0.round(2).tolist())
eps = pd.read_parquet("data/eps.parquet"); eps["y"] = eps.earnings_date.dt.tz_convert("America/New_York")
naj = eps[(eps.y > "2026-12-23") & eps.reported_eps.isna()].sort_values("y").groupby("ticker").y.first()
f = {r["t"]: r for r in L["spolki"]}; NAZWY = dict(AAPL="Apple", MSFT="Microsoft", GOOGL="Alphabet (Google)", AMZN="Amazon", META="Meta", NVDA="Nvidia", TSLA="Tesla", NFLX="Netflix", AMD="AMD", INTC="Intel", AVGO="Broadcom", ORCL="Oracle", CRM="Salesforce", ADBE="Adobe", QCOM="Qualcomm", CSCO="Cisco", IBM="IBM", TXN="Texas Instruments", MU="Micron", NOW="ServiceNow", PYPL="PayPal", JPM="JPMorgan", BAC="Bank of America", WFC="Wells Fargo", C="Citigroup", GS="Goldman Sachs", MS="Morgan Stanley", USB="U.S. Bancorp", PNC="PNC", TFC="Truist", COF="Capital One", SCHW="Charles Schwab", AXP="American Express", BLK="BlackRock", BK="BNY", WMT="Walmart", COST="Costco", HD="Home Depot", LOW="Lowe's", TGT="Target", NKE="Nike", MCD="McDonald's", SBUX="Starbucks", DIS="Disney", KO="Coca-Cola", PEP="PepsiCo", PG="Procter & Gamble", V="Visa", MA="Mastercard", UNH="UnitedHealth", JNJ="Johnson & Johnson", PFE="Pfizer", LLY="Eli Lilly", MRK="Merck", ABBV="AbbVie", ABT="Abbott", AMGN="Amgen", GILD="Gilead", MDT="Medtronic", XOM="ExxonMobil", CVX="Chevron", BA="Boeing", CAT="Caterpillar", GE="GE Aerospace", HON="Honeywell", UPS="UPS", FDX="FedEx", LMT="Lockheed Martin", DE="Deere", T="AT&T", VZ="Verizon", CMCSA="Comcast", TMUS="T-Mobile US", SNAP="Snap", ROKU="Roku", TWLO="Twilio", ETSY="Etsy", PINS="Pinterest", OKTA="Okta", DOCU="DocuSign", ZS="Zscaler", CRWD="CrowdStrike", SHOP="Shopify", UBER="Uber", LYFT="Lyft", W="Wayfair", CHWY="Chewy", PTON="Peloton", DDOG="Datadog", NET="Cloudflare", SFIX="Stitch Fix", BBY="Best Buy", DPZ="Domino's")
naj = naj.drop("ROKU", errors="ignore")                                  # Roku nie handluje od 6 XI 2026, Yahoo nadal podaje termin
def pora(t, g):                                                         # zwyczajowa minuta, ale tylko z raportów o tej porze dnia, co następny
    g = g.tail(8); po = naj[t].hour >= 12 if t in naj else g.faza.mode()[0] == "po"; h = g[(g.faza == "po") == po]; h = h if len(h) else g
    return int(np.median(h.t0.dt.hour * 60 + h.t0.dt.minute))
ost = {t: pora(t, g) for t, g in z.groupby("ticker")}
sp = [dict(t=t, n=NAZWY[t], g=GRUPA[t], ruch=f[t]["ruch"], r1=f[t]["ruch1"], gora=f[t]["gora"], pob=f[t]["pobite"], n1=f[t]["n1"], n2=f[t]["n2"], tn=f[t]["t_n"], ile=f[t]["n"], ny=int(ost[t]),
           nast=str(naj[t].date()) if t in naj else None, po=int(naj[t].hour >= 12) if t in naj else None) for t in SPOLKI]
dni, P, V = siatka("INTC"); i = dni.get_loc("2021-01-21") * M; w = range(690, 730)
intc = dict(m=[m + 240 for m in w], c=[round(float(P[i + m]), 2) for m in w], v=[round(P[i + m] * V[i + m] / 1e6, 1) for m in w], c1=round(float(P[i + M + 719]), 2))
kal = sorted([dict(t=t, d=str(y.date()), po=int(y.hour >= 12), ny=int(ost[t])) for t, y in naj.items() if str(y.date()) < "2027-03-15"], key=lambda r: (r["d"], r["ny"]))
os.makedirs("aplikacja", exist_ok=True)
D = dict(K=K, OS=OS, GR=GRUPY, SP=sp, EV=ev, L={k: v for k, v in L.items() if k not in ("siatka", "spolki")}, INTC=intc, KAL=kal, SW=json.load(open("data/swiezy.json")))
open("aplikacja/dane.js", "w").write("window.DANE=" + json.dumps(D, ensure_ascii=False, separators=(",", ":")).replace("NaN", "null") + ";\n")
print(len(z), "raportów,", round(os.path.getsize("aplikacja/dane.js") / 1e6, 2), "MB,", len(kal), "terminów"); print(kal[:4], intc["c1"], {t: f"{v//60}:{v%60:02d}" for t, v in list(ost.items())[:12]})
