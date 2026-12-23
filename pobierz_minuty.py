"""Świece 1-minutowe (z handlem przed i po sesji) tylko dla naszych spółek i SPY."""
import duckdb, os, sys, time
from concurrent.futures import ThreadPoolExecutor
from spolki import SPOLKI, STARE
U = "https://huggingface.co/datasets/mito0o852/OHLCV-1m/resolve/main/data/ohlcv_{}.parquet"
lista = ",".join(f"'{t}'" for t in SPOLKI + ["SPY"] + [v[0] for v in STARE.values()])
mies = [f"{y}-{m:02d}" for y in range(2018, 2027) for m in range(1, 13) if "2018-11" <= f"{y}-{m:02d}" <= "2026-03"]
os.makedirs("data/min", exist_ok=True)

def jeden(m):
    out = f"data/min/{m}.parquet"
    if os.path.exists(out): return
    for i in range(6):
        try:
            c = duckdb.connect(); c.execute("load httpfs; set timezone='UTC'; set threads=4; set http_timeout=120000")
            c.execute(f"""copy (select timestamp, ticker, close::float c, volume::double v
                from '{U.format(m)}' where ticker in ({lista}) order by ticker, timestamp) to '{out}.tmp' (format parquet, compression zstd)""")
            os.rename(out + ".tmp", out)
            print(m, c.execute(f"select count(*), count(distinct ticker) from '{out}'").fetchone(), flush=True); return
        except Exception as e:
            print(m, "BLAD", i, str(e)[:120], flush=True); time.sleep(10 * (i + 1))

with ThreadPoolExecutor(4) as ex: list(ex.map(jeden, mies))
print("KONIEC", len(os.listdir("data/min")))
