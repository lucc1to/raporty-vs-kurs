"""Przychody, zysk netto i koszty kwartalne z SEC XBRL (to samo, co w raportach 10-Q/10-K)."""
import time, requests, pandas as pd
from spolki import SPOLKI
s = requests.Session(); s.headers["User-Agent"] = "earnings-event-study/1.0"
mapa = {v["ticker"]: v["cik_str"] for v in s.get("https://www.sec.gov/files/company_tickers.json").json().values()}
CIKI = {"BK": [1390777], "BLK": [1364742, mapa["BLK"]], "XOM": [34088, mapa["XOM"]], "ROKU": [1428439]}
TAGI = {"przychod": ["RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues", "RevenuesNetOfInterestExpense", "SalesRevenueNet",
                     "RevenueFromContractWithCustomerIncludingAssessedTax"],
        "zysk": ["NetIncomeLoss", "ProfitLoss", "NetIncomeLossAvailableToCommonStockholdersBasic"],
        "koszty": ["CostsAndExpenses", "NoninterestExpense", "OperatingExpenses", "BenefitsLossesAndExpenses"]}
W = []
for t in SPOLKI:
    for cik in CIKI.get(t) or [mapa[t]]:
        for pr in range(4):
            r = s.get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json", timeout=90); time.sleep(0.2)
            if r.ok or r.status_code == 404: break
            time.sleep(3)
        if not r.ok: print(t, r.status_code); continue
        f = r.json()["facts"].get("us-gaap", {})
        for miara, tagi in TAGI.items():
            for pri, tag in enumerate(tagi):
                for x in f.get(tag, {}).get("units", {}).get("USD", []):
                    if "start" in x and x["end"] >= "2017-06-01": W.append((t, miara, pri, x["start"], x["end"], x["val"], x["filed"]))
    print(t, end=" ", flush=True)
d = pd.DataFrame(W, columns="ticker miara pri start end val filed".split())
d["start"] = pd.to_datetime(d.start); d["end"] = pd.to_datetime(d.end); d["dl"] = (d.end - d.start).dt.days
d = d.sort_values("filed").drop_duplicates(["ticker", "miara", "pri", "start", "end"], keep="first")
q = d[d.dl.between(75, 105)]
# IV kwartał rzadko jest podany wprost: rok minus dziewięć miesięcy
fy = d[d.dl.between(340, 380)]; m9 = d[d.dl.between(255, 290)]
x = fy.merge(m9, on=["ticker", "miara", "pri", "start"], suffixes=("", "_9")); x = x[(x.end - x.end_9).dt.days.between(75, 105)]
x["val"] = x.val - x.val_9; x["start"] = x.end_9
q = pd.concat([q, x[q.columns]]).drop_duplicates(["ticker", "miara", "pri", "end"])
p = q.copy(); p["end"] = p.end + pd.DateOffset(years=1)
q = pd.merge_asof(q.sort_values("end"), p[["ticker", "miara", "pri", "end", "val"]].sort_values("end"), on="end", by=["ticker", "miara", "pri"],
                  direction="nearest", tolerance=pd.Timedelta("12D"), suffixes=("", "_rok"))
q = q.dropna(subset=["val_rok"]).sort_values("pri").drop_duplicates(["ticker", "miara", "end"])
q["rr"] = (q.val - q.val_rok) / q.val_rok.abs()
q[["ticker", "miara", "end", "val", "val_rok", "rr"]].to_parquet("data/wyniki.parquet"); print("\n", q.groupby("miara").ticker.agg(["size", "nunique"]))
