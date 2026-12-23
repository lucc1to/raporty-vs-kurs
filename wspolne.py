"""Wczytywanie minut do gęstej siatki dzień x minuta (4:00-20:00 Nowy Jork, 960 minut)."""
import duckdb, numpy as np, pandas as pd
from spolki import STARE
M = 960

def siatka(t):
    """Zwraca (dni, P, V): P = ostatnia znana cena (ffill), V = wolumen w sztukach, 0 gdy brak handlu."""
    war = f"ticker='{t}'"
    if t in STARE:
        st, od = STARE[t]
        war = f"((ticker='{t}' and timestamp>='{od}') or (ticker='{st}' and timestamp<'{od}'))"
    c = duckdb.connect(); c.execute("set timezone='America/New_York'")
    d = c.execute(f"""select timestamp::date d, (hour(timestamp)*60+minute(timestamp)-240)::int m, c, v
        from read_parquet('data/min/*.parquet', union_by_name=true) where {war} order by timestamp""").df()
    d = d[(d.m >= 0) & (d.m < M)]
    # dzień handlowy = taki, w którym był handel w zwykłej sesji
    ses = d[(d.m >= 330) & (d.m < 720)].groupby("d").size(); dni = pd.DatetimeIndex(ses[ses > 60].index)
    d = d[d.d.isin(dni)]; i = dni.get_indexer(pd.DatetimeIndex(d.d)); m = d.m.to_numpy()
    P = np.full(len(dni) * M, np.nan); V = np.zeros(len(dni) * M)
    P[i * M + m] = d.c; V[i * M + m] = d.v
    return dni, pd.Series(P).ffill().to_numpy(), V
