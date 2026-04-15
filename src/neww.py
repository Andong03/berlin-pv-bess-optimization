from load_prices import load_prices_2025
from load_solar import load_solar_2025
from load_weather import load_weather_2025

import pandas as pd
import os

# Hier ggf. deine Funktionen importieren, falls sie in anderen Dateien liegen
# from data_parsers import load_weather_2025, load_solar_2025, load_prices_2025


def create_combined_dataset(path_weather, path_solar, path_prices, output_path):
    # 1. Daten einzeln laden
    df_weather = load_weather_2025(path_weather)
    df_solar = load_solar_2025(path_solar)
    df_prices = load_prices_2025(path_prices)

    # --- DEBUG: Längen prüfen ---
    def print_stats(name, df):
        print(f"--- {name} ---")
        print(f"Zeilen: {len(df)}")
        if not df.empty:
            print(f"Start: {df.index.min()}")
            print(f"Ende:  {df.index.max()}")
            # Prüfen auf Duplikate
            if df.index.duplicated().any():
                print(f"⚠️ Warnung: {name} enthält Duplikate im Index!")
        print()

    print_stats("Wetter (Temperature)", df_weather)
    print_stats("Solar (GHI/DHI)", df_solar)
    print_stats("Preise (Spotpreis)", df_prices)

    # 2. Zeitzone für Preise setzen (falls nötig)
    if df_prices.index.tz is None:
        df_prices.index = df_prices.index.tz_localize(
            "Europe/Berlin", ambiguous="infer"
        )

    # 3. Zusammenfügen
    print("Füge Datensätze zusammen (Inner Join)...")
    combined_df = df_solar.join([df_weather, df_prices], how="inner")

    # 4. Analyse der fehlenden 380 Stunden
    expected_hours = 8760  # Für ein Nicht-Schaltjahr wie 2025
    if len(combined_df) < expected_hours:
        missing = expected_hours - len(combined_df)
        print(f"⚠️ Fehlende Stunden im Endergebnis: {missing}")

        # Check: Wo liegen die Lücken? (Beispiel für die ersten 5 Lücken)
        full_range = pd.date_range(
            start="2025-01-01 00:00:00",
            end="2025-12-31 23:00:00",
            freq="H",
            tz="Europe/Berlin",
        )
        missing_indices = full_range.difference(combined_df.index)
        if not missing_indices.empty:
            print(f"Erste 5 fehlende Zeitstempel: {missing_indices[:5].tolist()}")

    # Speichern
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    combined_df.to_csv(output_path)
    return combined_df


if __name__ == "__main__":
    # WICHTIG: r"..." vor den Pfaden verhindert die SyntaxWarnings!
    WEATHER_FILE = r"data\produkt_tu_stunde_20240731_20260131_00403.txt"
    SOLAR_FILE = r"data\produkt_st_stunde_19451231_20251231_03987.txt"
    PRICE_FILE = r"data\strompreise26stunden.csv"

    OUTPUT_FILE = r"data\processed\berlin_2025_combined.csv"

    create_combined_dataset(WEATHER_FILE, SOLAR_FILE, PRICE_FILE, OUTPUT_FILE)
