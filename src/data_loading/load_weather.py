import pandas as pd
import numpy as np
import matplotlib.pyplot as plt


def load_weather(path: str, year: int) -> pd.DataFrame:
    df_w = pd.read_csv(path, sep=";", skipinitialspace=True)

    # 1. Zeitstempel parsen
    df_w["t"] = pd.to_datetime(df_w["MESS_DATUM"], format="%Y%m%d%H")

    # 2. Zeitzonen anpassen
    df_w = df_w.set_index("t")
    df_w.index = df_w.index.tz_localize("UTC").tz_convert("Europe/Berlin")

    # 3. Filtern
    df_w = df_w[df_w.index.year == year]

    # 4. Spalten aufräumen
    df_w = df_w.rename(columns={"TT_TU": "temperature"})
    df_w = df_w[["temperature"]].sort_index()

    # 5. NEU: Fehlerwerte zählen und Warnung ausgeben
    error_count = (df_w["temperature"] == -999).sum()
    if error_count > 0:
        print(
            f"⚠️ Warnung [Wetter-Daten]: In der Datei wurden {error_count} fehlerhafte Werte (-999) gefunden. Sie werden für die spätere Interpolation durch NaN ersetzt."
        )

    # 6. Fehlerwerte (-999) durch NaN ersetzen
    df_w["temperature"] = df_w["temperature"].replace(-999, np.nan)

    return df_w


#################################################

if __name__ == "__main__":

    PATH = "data/Temperature/Temperature_Berlin.txt"  # Pfad anpassen

    df_w = load_weather(PATH, 2025)

    print(df_w.head(10))

    print(f"Zeilen: {len(df_w)} | NaNs: {df_w['temperature'].isna().sum()}")

    df_w["temperature"].plot()
    plt.xlabel("Time")
    plt.ylabel("Temperature (°C)")
    plt.title("DWD hourly temperature (2025)")
    plt.tight_layout()
    plt.show()

    print("\n--- LÜCKEN-ANALYSE FÜR df_w ---")

    # 1. Prüfung auf NaN-Werte (Fehlende Daten in existierenden Zeilen)
    nans = df_w[df_w["temperature"].isna()]
    print(f"Anzahl NaN-Werte: {len(nans)}")
    if len(nans) > 0:
        print("\nErste 5 Zeitstempel mit NaN-Werten:")
        print(nans.head())

    # 2. Prüfung auf Zeitsprünge (Komplett fehlende Zeilen im Kalender)
    # Wir bauen einen lückenlosen Referenzkalender für das Jahr
    ideal_index = pd.date_range(
        start="2025-01-01 00:00", end="2025-12-31 23:00", freq="1h", tz="Europe/Berlin"
    )
    missing_times = ideal_index.difference(df_w.index)

    print(f"\nAnzahl komplett fehlender Stunden: {len(missing_times)}")
    if len(missing_times) > 0:
        print("\nErste 5 komplett fehlende Zeitstempel:")
        print(missing_times[:5])
        print(f"\nLetzter komplett fehlender Zeitstempel: {missing_times[-1]}")
