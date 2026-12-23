"""Yahoo: EPS prognoza vs wynik, dzienne kursy (skorygowane o splity i dywidendy), najbliższe terminy."""
import time, pandas as pd, yfinance as yf
from spolki import SPOLKI
eps, kal = [], []
for t in SPOLKI:
    for i in range(3):
        try:
            d = yf.Ticker(t).get_earnings_dates(limit=60)
            if d is None: raise ValueError("pusto")
            d = d.reset_index(); d.columns = [c.lower().replace(" ", "_").replace("(%)", "proc") for c in d.columns]
            d["ticker"] = t; d["earnings_date"] = pd.to_datetime(d.earnings_date, utc=True); eps.append(d); break
        except Exception as e:
            print(t, "blad", str(e)[:80], flush=True); time.sleep(3)
    time.sleep(0.3)
e = pd.concat(eps); e.to_parquet("data/eps.parquet"); print(len(e), e.ticker.nunique(), e.columns.tolist())
naj = e[e.earnings_date > pd.Timestamp.now(tz="UTC")].sort_values("earnings_date").groupby("ticker").first()
print(naj.earnings_date.dt.tz_convert("America/New_York").sort_values().head(60).to_string())
px = yf.download(SPOLKI + ["SPY", "QQQ", "BRK-B", "GURU", "GVIP", "NANC", "GOP", "KRUZ"], start="2018-11-01", auto_adjust=True, progress=False, threads=4)
px["Close"].to_parquet("data/dzienne.parquet"); px["Volume"].to_parquet("data/dzienne_wol.parquet")
print(px["Close"].notna().sum().sort_values().head(12))
