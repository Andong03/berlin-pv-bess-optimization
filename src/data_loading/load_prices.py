import pandas as pd


# Returns a dataframe with hourly wholesale electricity prices "spotprice" in EUR/kWh
def load_prices(path: str) -> pd.DataFrame:
    df = pd.read_csv(path, sep=";")

    df["t"] = pd.to_datetime(df["Datum von"], dayfirst=True)

    col = "Deutschland/Luxemburg [€/MWh] Berechnete Auflösungen"

    df[col] = df[col].astype(str).str.replace(",", ".", regex=False)
    df["price_eur_per_kwh"] = pd.to_numeric(df[col], errors="coerce") / 1000

    prices = df[["t", "price_eur_per_kwh"]].set_index("t").sort_index()
    prices = prices.rename(columns={"price_eur_per_kwh": "spotprice"})

    return prices
