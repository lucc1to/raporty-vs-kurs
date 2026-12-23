"""Lista spółek. Ustalona PRZED policzeniem czegokolwiek, żeby nie dobierać pod wynik."""

GRUPY = {
    "bigtech": "AAPL MSFT GOOGL AMZN META NVDA TSLA NFLX",
    "tech": "AMD INTC AVGO ORCL CRM ADBE QCOM CSCO IBM TXN MU NOW PYPL",
    "banki": "JPM BAC WFC C GS MS USB PNC TFC COF SCHW AXP BLK BK",
    "konsument": "WMT COST HD LOW TGT NKE MCD SBUX DIS KO PEP PG V MA",
    "zdrowie": "UNH JNJ PFE LLY MRK ABBV ABT AMGN GILD MDT",
    "przemysl": "XOM CVX BA CAT GE HON UPS FDX LMT DE T VZ CMCSA TMUS",
    # mniejsze i bardziej nerwowe, do porównania z gigantami
    "mniejsze": "SNAP ROKU TWLO ETSY PINS OKTA DOCU ZS CRWD SHOP UBER LYFT W CHWY PTON DDOG NET SFIX BBY DPZ",
}
GRUPY = {g: t.split() for g, t in GRUPY.items()}
GRUPA = {t: g for g, ts in GRUPY.items() for t in ts}
SPOLKI = list(GRUPA)

# Zmiany tickera: (stary, pierwszy dzień nowego). META przed 9 VI 2022 to był zupełnie inny ETF!
STARE = {"META": ("FB", "2022-06-09")}
