"""Godziny publikacji wyników: SEC 8-K, punkt 2.02 (Results of Operations), co do sekundy."""

import time

import pandas as pd
import requests

from spolki import GRUPA, SPOLKI

s = requests.Session()
s.headers["User-Agent"] = "earnings-event-study/1.0"


def get(url):
    for i in range(5):
        r = s.get(url, timeout=30)
        time.sleep(0.15)
        if r.ok:
            return r.json()
        time.sleep(2 * (i + 1))
    raise RuntimeError(f"{r.status_code} {url}")


mapa = {
    v["ticker"]: v["cik_str"]
    for v in get("https://www.sec.gov/files/company_tickers.json").values()
}
# spółki, które zmieniły ticker albo numer CIK (BlackRock: nowy podmiot od X 2024)
CIKI = {"BK": [1390777], "BLK": [1364742, mapa["BLK"]], "XOM": [34088, mapa["XOM"]], "ROKU": [1428439]}
wiersze = []
for t in SPOLKI:
    czesci = []
    for cik in CIKI.get(t) or [mapa[t]]:
        d = get(f"https://data.sec.gov/submissions/CIK{cik:010d}.json")
        czesci += [d["filings"]["recent"]] + [
            get("https://data.sec.gov/submissions/" + f["name"])
            for f in d["filings"]["files"]
            if f["filingTo"] >= "2018-12-01"
        ]
    n0 = len(wiersze)
    for c in czesci:
        for form, items, acc, nr, rep in zip(
            c["form"],
            c["items"],
            c["acceptanceDateTime"],
            c["accessionNumber"],
            c["reportDate"],
        ):
            if form == "8-K" and "2.02" in items and acc >= "2019-01-01":
                wiersze.append(
                    dict(
                        ticker=t,
                        grupa=GRUPA[t],
                        sec_utc=acc,
                        items=items,
                        nr=nr,
                        okres=rep,
                    )
                )
    print(t, len(wiersze) - n0, end=" | ", flush=True)
df = pd.DataFrame(wiersze)
df["sec_utc"] = pd.to_datetime(df.sec_utc, utc=True)
df["sec_ny"] = df.sec_utc.dt.tz_convert("America/New_York")
df = df.sort_values(["ticker", "sec_utc"]).drop_duplicates("nr")
df.to_parquet("data/sec_8k.parquet")
print("\nrazem", len(df))
print(df[df.ticker == "AAPL"][["sec_ny", "items"]].tail(8).to_string())
