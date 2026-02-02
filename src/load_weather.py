import pandas as pd
import matplotlib.pyplot as plt


def load_weather_2025(path: str) -> pd.DataFrame:
    # Pfad anpassen auf deine Datei im data-Ordner

    df_w = pd.read_csv(path, sep=";", skipinitialspace=True)

    # Zeitstempel parsen: YYYYMMDDHH
    df_w["t"] = pd.to_datetime(df_w["MESS_DATUM"], format="%Y%m%d%H")

    df_w = df_w[(df_w["t"] >= "2025-01-01") & (df_w["t"] < "2026-01-01")]

    # Spalten aufräumen: nur was du brauchst
    df_w = df_w[["t", "TT_TU"]].set_index("t").sort_index()

    df_w.index = df_w.index.tz_localize(
        "Europe/Berlin", ambiguous="NaT", nonexistent="shift_forward"
    )

    return df_w


#################################################

if __name__ == "__main__":

    PATH = "data/produkt_tu_stunde_20240731_20260131_04300.txt"

    df_w = load_weather_2025(PATH)

    print(df_w.head(10))

    df_w["TT_TU"].plot()
    plt.xlabel("Time")
    plt.ylabel("Temperature (°C)")
    plt.title("DWD hourly temperature (2025)")
    plt.tight_layout()
    plt.show()
