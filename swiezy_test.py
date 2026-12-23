"""Drugi ślepy test: sezon X-XII 2026 na świecach 5-minutowych z Yahoo (reguły w REGULA.md)."""
import json, os, numpy as np, pandas as pd, yfinance as yf
from spolki import SPOLKI, GRUPA
ALIAS = {"BK": "BNY"}
if not os.path.exists("data/m5.parquet"):
    cz = []
    for t in SPOLKI:
        try:
            d = yf.Ticker(ALIAS.get(t, t)).history(period="60d", interval="5m", prepost=True, auto_adjust=False)
            if len(d): cz.append(pd.DataFrame(dict(ticker=t, ts=d.index.tz_convert("America/New_York").tz_localize(None), c=d.Close.to_numpy())))
        except Exception as e: print(t, str(e)[:80])
    pd.concat(cz).to_parquet("data/m5.parquet")
m5 = pd.read_parquet("data/m5.parquet"); print("spółek ze świecami:", m5.ticker.nunique(), m5.ts.min(), m5.ts.max())
eps, sec = pd.read_parquet("data/eps.parquet"), pd.read_parquet("data/sec_8k.parquet"); W = []
for t, g in m5.groupby("ticker"):
    g = g.dropna().set_index("ts").c.sort_index(); g = g[~g.index.duplicated()]
    e = eps[(eps.ticker == t) & eps.reported_eps.notna()].copy(); e["y"] = e.earnings_date.dt.tz_convert("America/New_York").dt.tz_localize(None)
    s = sec[sec.ticker == t].sec_ny.dt.tz_localize(None)
    for r in e[(e.y >= "2026-10-01")].drop_duplicates("y").itertuples():
        dt = (s - r.y).dt.total_seconds() / 60; y = r.y
        if len(dt) and dt.abs().min() < 36 * 60 and s.iloc[dt.abs().argmin()] < y: y = s.iloc[dt.abs().argmin()].floor("h")
        if y.hour == 15: y = y.normalize() + pd.Timedelta(hours=16)
        o = g[(g.index >= y) & (g.index < y + pd.Timedelta(minutes=119))]; prz = g[g.index < y]
        if not len(o) or not len(prz): continue
        x = pd.concat([prz.tail(1), o]); r5 = np.log(x / x.shift(1)).dropna(); h = r5[r5.abs() >= .01]
        if not len(h): W.append(dict(ticker=t, y=y, p10=np.nan)); continue
        i = g.index.get_loc(h.index[0]); T0 = g.index[i]; p0 = g.iloc[i - 1]
        if i + 2 >= len(g) or (g.index[i + 2] - T0).total_seconds() > 1800: continue
        faza = "przed" if T0.hour * 60 + T0.minute < 570 else "po" if T0.hour >= 16 else "w trakcie"
        ses = g.between_time("09:30", "15:55"); ses = ses[ses.index > g.index[i + 2]]
        if faza == "w trakcie" or not len(ses): continue
        d1 = ses[ses.index.normalize() == ses.index[0].normalize()]
        w = dict(ticker=t, grupa=GRUPA[t], t0=T0, faza=faza, p0=p0, p10=np.log(g.iloc[i + 1] / p0), e=np.log(g.iloc[i + 2] / p0), c1=np.log(d1.iloc[-1] / p0), pelna=len(d1) > 38)
        W.append(w)
z = pd.DataFrame(W); print("raportów w sezonie:", len(z), " z ruchem >=1% w świecy:", z.t0.notna().sum()); z = z[z.t0.notna() & z.pelna.eq(True)]
z["b"] = np.sign(z.p10) * (z.c1 - z.e); z["n"] = z.b - np.interp(15, [5, 15], [.0030, .0015]) - .00042
def st(x, d):
    n = len(x)
    if n < 3: return dict(n=n)
    se = np.sqrt((pd.Series(x - x.mean()).groupby(d).sum() ** 2).sum()) / n
    return dict(n=n, sr=round(x.mean() * 100, 2), t=round(x.mean() / se, 2), plus=round((x > 0).mean() * 100, 1), med=round(np.median(x) * 100, 2))
q = z[z.p10.abs() >= .03]; O = {}
for nz, g in {"A wszystkie": q, "B tech": q[q.grupa == "tech"], "bigtech": q[q.grupa == "bigtech"], "bez progu 3%": z}.items():
    d = g.t0.dt.normalize().to_numpy(); O[nz] = dict(brutto=st(g.b.to_numpy(), d), netto=st(g.n.to_numpy(), d)); print(nz, O[nz])
print(q[q.grupa.isin(["tech", "bigtech"])][["ticker", "t0", "p10", "e", "c1", "b"]].round(4).to_string())
q.assign(t0=q.t0.astype(str)).to_parquet("data/swiezy.parquet"); json.dump(O, open("data/swiezy.json", "w"), default=float)
