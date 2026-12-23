"""Dogrywa kursy dzienne, których Yahoo nie oddało za pierwszym razem (baza yfinance się zablokowała)."""
import pandas as pd, yfinance as yf
c, v = pd.read_parquet("data/dzienne.parquet"), pd.read_parquet("data/dzienne_wol.parquet")
ALIAS = {"BK": ["BK", "BNY"], "ROKU": ["ROKU"]}
for t in [t for t in c.columns if c[t].notna().sum() < 200 and t != "KRUZ"]:
    for a in ALIAS.get(t, [t]):
        d = yf.Ticker(a).history(start="2018-11-01", auto_adjust=True)
        if len(d) > 200:
            d.index = d.index.tz_localize(None).normalize()
            c[t] = d.Close.reindex(c.index); v[t] = d.Volume.reindex(c.index); break
    print(t, a, c[t].notna().sum())
c.to_parquet("data/dzienne.parquet"); v.to_parquet("data/dzienne_wol.parquet")
