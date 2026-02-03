import pandas as pd
import matplotlib.pyplot as plt

# Returns a dataframe with hourly wholesale electricity prices in EUR/kWh


def load_prices_2025(path: str) -> pd.DataFrame:
    df = pd.read_csv(path, sep=";")

    df["t"] = pd.to_datetime(df["Datum von"], dayfirst=True)

    col = "Deutschland/Luxemburg [€/MWh] Berechnete Auflösungen"

    df[col] = df[col].astype(str).str.replace(",", ".", regex=False)
    df["price_eur_per_kwh"] = pd.to_numeric(df[col], errors="coerce") / 1000

    prices = df[["t", "price_eur_per_kwh"]].set_index("t").sort_index()

    prices = prices.rename(columns={"price_eur_per_kwh": "spotprice"})

    return prices


########################################

if __name__ == "__main__":

    PATH = "data/strompreise26stunden.csv"

    prices = load_prices_2025(PATH)

    prices["price_eur_per_kwh"].plot()
    plt.xlabel("Time")
    plt.ylabel("Price (€/kWh)")
    plt.title("DE/LU price time series")
    plt.tight_layout()
    plt.show()
