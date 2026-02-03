import pandas as pd
import matplotlib.pyplot as plt
import numpy as np  # Für NaN handling


def load_weather_2025(path: str) -> pd.DataFrame:
    df_w = pd.read_csv(path, sep=";", skipinitialspace=True)

    # 1. Zeitstempel parsen
    df_w["t"] = pd.to_datetime(df_w["MESS_DATUM"], format="%Y%m%d%H")

    # 2. WICHTIG: Erst als UTC markieren, dann nach Berlin konvertieren
    # DWD Rohdaten sind immer UTC!
    df_w = df_w.set_index("t")
    df_w.index = df_w.index.tz_localize("UTC").tz_convert("Europe/Berlin")

    # 3. Jetzt filtern (nachdem wir korrekte Berliner Zeit haben)
    df_w = df_w[df_w.index.year == 2025]  # Eleganter als String-Vergleich

    # 4. Spalten umbenennen und aufräumen
    df_w = df_w.rename(columns={"TT_TU": "temperature"})
    df_w = df_w[["temperature"]].sort_index()

    # 5. Fehlerwerte (-999) durch NaN ersetzen
    df_w["temperature"] = df_w["temperature"].replace(-999, np.nan)

    return df_w


#################################################

if __name__ == "__main__":

    PATH = "data/produkt_tu_stunde_20240731_20260131_04300.txt"

    df_w = load_weather_2025(PATH)

    print(df_w.head(10))

    df_w["temperature"].plot()
    plt.xlabel("Time")
    plt.ylabel("Temperature (°C)")
    plt.title("DWD hourly temperature (2025)")
    plt.tight_layout()
    plt.show()
