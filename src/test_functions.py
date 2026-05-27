import pandas as pd
import os

import pandas as pd
import glob
import os


def merge_nsrdb_files(folder_path: str, output_path: str) -> pd.DataFrame:
    """
    Liest alle NSRDB CSV-Dateien in einem Ordner ein, baut den Zeitstempel
    und kombiniert sie zu einem durchgehenden Datensatz.
    """
    print(f"Suche nach CSV-Dateien in: {folder_path}")

    # Nutze Raw-Strings oder os.path.join für Windows-Pfade
    search_pattern = os.path.join(folder_path, "*.csv")
    all_files = glob.glob(search_pattern)

    if not all_files:
        print("❌ Keine CSV-Dateien gefunden. Bitte Pfad überprüfen.")
        return pd.DataFrame()

    print(f"✅ {len(all_files)} Dateien gefunden. Starte Verarbeitung...")

    df_list = []

    for file in all_files:
        # skiprows=2 ist der Schlüssel: Überspringt die zwei Metadaten-Zeilen
        df = pd.read_csv(file, skiprows=2)

        # Zeitstempel aus den 5 Einzelspalten generieren
        df["t"] = pd.to_datetime(df[["Year", "Month", "Day", "Hour", "Minute"]])
        df = df.set_index("t")

        # Überflüssige Datums-Spalten abwerfen
        df = df.drop(columns=["Year", "Month", "Day", "Hour", "Minute"])

        df_list.append(df)

    # Alle Jahre zu einem großen DataFrame zusammenfügen und chronologisch sortieren
    print("Füge Daten zusammen...")
    combined_df = pd.concat(df_list).sort_index()

    # Spalten umbenennen, damit sie zu deiner vorherigen Struktur passen
    combined_df = combined_df.rename(
        columns={
            "Temperature": "temperature",
            "GHI": "global_irr",
            "DHI": "diffuse_irr",
            "DNI": "dni",
            "Wind Speed": "wind_speed",
        }
    )

    # NREL-Daten nutzen ganzjährig die Standardzeit (UTC-8) ohne Sommerzeitsprung!
    if combined_df.index.tz is None:
        combined_df.index = combined_df.index.tz_localize("-08:00")

    # Speichern
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    combined_df.to_csv(output_path)
    print(f"✅ Fertig! Gespeichert unter: {output_path}")
    print(f"Gesamtzeilen: {len(combined_df)}")

    return combined_df


# # --- AUFRUF ---
# if __name__ == "__main__":
#     # Pfad zu deinem Ordner mit den 20 CSV-Dateien (nutze r"..." für Windows)
#     INPUT_FOLDER = "data/San Francicso"
#     OUTPUT_FILE = "data/san_francisco_2005_2024_combined.csv"

#     final_data = merge_nsrdb_files(INPUT_FOLDER, OUTPUT_FILE)


def export_to_dwd_format(combined_df: pd.DataFrame, out_dir: str):
    """
    Nimmt den kombinierten NREL-Datensatz und exportiert ihn als
    zwei DWD-kompatible TXT-Dateien (Temperatur & Solar).
    """
    os.makedirs(out_dir, exist_ok=True)

    # ---------------------------------------------------------
    # 1. TEMPERATUR-DATEI (TT_TU)
    # ---------------------------------------------------------
    df_temp = pd.DataFrame()
    df_temp["STATIONS_ID"] = 9999  # Dummy-ID

    # DWD erwartet UTC in den Rohdaten. Wir rechnen den Index (z.B. PST) nach UTC um.
    if combined_df.index.tz is not None:
        index_utc = combined_df.index.tz_convert("UTC")
    else:
        index_utc = combined_df.index

    df_temp["MESS_DATUM"] = index_utc.strftime("%Y%m%d%H")
    df_temp["QN_9"] = 3  # Dummy-Qualitätsbyte
    df_temp["TT_TU"] = combined_df["temperature"].round(1)
    df_temp["RF_TU"] = 0.0  # Dummy relative Luftfeuchte
    df_temp["eor"] = "eor"  # End-of-record Marker

    path_temp = os.path.join(out_dir, "mock_temperatur_dwd.txt")
    # sep=";" erzeugt exakt das DWD-Format
    df_temp.to_csv(path_temp, sep=";", index=False)

    # ---------------------------------------------------------
    # 2. SOLAR-DATEI (FG_LBERG, FD_LBERG)
    # ---------------------------------------------------------
    df_solar = pd.DataFrame()
    df_solar["STATIONS_ID"] = 9999
    # Format YYYYMMDDHH:MM
    df_solar["MESS_DATUM"] = combined_df.index.strftime("%Y%m%d%H:%M")
    df_solar["QN_592"] = 1
    df_solar["ATMO_LBERG"] = 0.0  # Dummy

    # WICHTIG: Künstlicher Rückbau auf J/cm² (DWD-Rohformat),
    # damit deine load_solar Funktion (x 2.777) wieder korrekt auf W/m² kommt!
    factor = 2.7777777778
    df_solar["FD_LBERG"] = (combined_df["diffuse_irr"] / factor).round(2)
    df_solar["FG_LBERG"] = (combined_df["global_irr"] / factor).round(2)

    df_solar["SD_LBERG"] = 0  # Dummy Sonnenscheindauer
    df_solar["ZENIT"] = 0.0  # Dummy (Berechnet pvlib sowieso neu)

    # Deine Funktion liest MESS_DATUM_WOZ ein, also packen wir hier die lokale Zeit rein
    df_solar["MESS_DATUM_WOZ"] = combined_df.index.strftime("%Y%m%d%H:%M")
    df_solar["eor"] = "eor"

    path_solar = os.path.join(out_dir, "mock_solar_dwd.txt")
    df_solar.to_csv(path_solar, sep=";", index=False)

    print(f"✅ Temperatur im DWD-Format exportiert: {path_temp}")
    print(f"✅ Solar im DWD-Format exportiert: {path_solar}")

    import sys


import os
import pandas as pd

import config as cfgmod
from main import run_simulation


import sys
import os
import pandas as pd
import numpy as np

# Pfad anpassen, um src-Module zu laden
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import config as cfgmod
from main import run_simulation


def analyze_simultaneous_flows(hardware_case="Standard Household"):
    """
    Analysiert alle 1D-Sweep-Szenarien auf gleichzeitigen Stromimport und -export.
    Nutzt ausschließlich die Sweep-Daten aus dem Cache.
    """
    print(f"Starte Analyse für: {hardware_case}")

    # Die Spaltennamen müssen mit denen aus deiner battery_optimization.py übereinstimmen.
    # Üblich sind 'P_grid_import' und 'P_grid_export' oder 'P_import'/'P_export'.
    # Ich verwende hier Platzhalter, bitte ggf. anpassen:
    COL_IMPORT = "grid_import"  # Beispiel: 'P_grid_import' oder 'P_import'
    COL_EXPORT = "grid_export"  # Beispiel: 'P_grid_export' oder 'P_export'
    EPSILON = 1e-4  # Toleranz für numerisches Rauschen des Solvers

    results = []

    # Filter: Nur Szenarien, die mit "Sweep_" beginnen (die 1D-Ranges aus config.py)
    sweep_keys = [k for k in cfgmod.SENSITIVITIES.keys() if k.startswith("Sweep_")]

    if not sweep_keys:
        print("Keine Sweep-Szenarien in config.SENSITIVITIES gefunden!")
        return

    for i, sens_key in enumerate(sweep_keys, 1):
        print(f"[{i}/{len(sweep_keys)}] Lade Szenario: {sens_key}")

        # Aufruf exakt nach Signatur in main.py: (location, hardware_case, sensitivity_case, use_cache)
        try:
            out = run_simulation("Berlin", hardware_case, sens_key, use_cache=True)

            timeseries_dict = out["timeseries_battery"]
            row_data = {"Scenario": sens_key}

            # Über die 4 Regulations-Fälle (A, B, C, D) iterieren
            for reg_case, df_ts in timeseries_dict.items():
                if COL_IMPORT in df_ts.columns and COL_EXPORT in df_ts.columns:
                    # Zähle Stunden, in denen beides > 0 ist
                    mask = (df_ts[COL_IMPORT] > EPSILON) & (df_ts[COL_EXPORT] > EPSILON)
                    sim_hours = mask.sum()
                    row_data[reg_case] = sim_hours
                else:
                    row_data[reg_case] = "N/A"  # Spalten nicht gefunden

            results.append(row_data)

        except Exception as e:
            print(f"Fehler beim Laden von {sens_key}: {e}")

    # Tabelle erstellen und anzeigen
    df_table = pd.DataFrame(results)
    if not df_table.empty:
        df_table.set_index("Scenario", inplace=True)
        print("\n" + "=" * 60)
        print("STUNDEN MIT GLEICHZEITIGEM IMPORT & EXPORT")
        print("=" * 60)
        print(df_table.to_string())
        print("=" * 60)
    return df_table


# --- AUFRUF ---
if __name__ == "__main__":
    # Wir tun so, als hättest du die San Francisco Daten gerade als 'final_data' vorliegen

    analyze_simultaneous_flows()

    pass
