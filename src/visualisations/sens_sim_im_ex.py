import sys
import os
import pandas as pd
import numpy as np

import config as cfgmod
from main import run_simulation

# Pfad anpassen, um src-Module zu laden
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))


def analyze_simultaneous_flows(
    hardware_case="Standard Household", out_dir="dashboard_files"
):
    """
    Analysiert alle 1D-Sweep-Szenarien auf gleichzeitigen Stromimport und -export.
    Berechnet die Anzahl der Stunden und den daraus resultierenden Arbitrage-Gewinn.
    Nutzt ausschließlich die Sweep-Daten aus dem Cache und speichert das Ergebnis als HTML.
    """
    print(f"Starte Analyse für: {hardware_case}")

    # Spaltennamen aus der battery_optimization.py
    COL_IMPORT = "grid_import"
    COL_EXPORT = "grid_export"
    COL_PRICE_IN = "used_import_price"
    COL_PRICE_OUT = "used_export_price"

    EPSILON = 1e-4  # Toleranz für numerisches Rauschen des Solvers

    results_hours = []
    results_profit = []

    # Filter: Nur Szenarien, die mit "Sweep_" beginnen
    sweep_keys = [k for k in cfgmod.SENSITIVITIES.keys() if k.startswith("Sweep_")]

    if not sweep_keys:
        print("Keine Sweep-Szenarien in config.SENSITIVITIES gefunden!")
        return

    for i, sens_key in enumerate(sweep_keys, 1):
        print(f"[{i}/{len(sweep_keys)}] Lade Szenario: {sens_key}")

        try:
            out = run_simulation("Berlin", hardware_case, sens_key, use_cache=True)

            timeseries_dict = out["timeseries_battery"]
            row_hours = {"Scenario": sens_key}
            row_profit = {"Scenario": sens_key}

            # Über die 4 Regulations-Fälle (A, B, C, D) iterieren
            for reg_case, df_ts in timeseries_dict.items():
                if COL_IMPORT in df_ts.columns and COL_EXPORT in df_ts.columns:

                    # Zähle Stunden, in denen beides > EPSILON ist
                    mask = (df_ts[COL_IMPORT] > EPSILON) & (df_ts[COL_EXPORT] > EPSILON)
                    sim_hours = mask.sum()
                    row_hours[reg_case] = sim_hours

                    # Gewinn berechnen, falls solche Stunden existieren
                    if (
                        sim_hours > 0
                        and COL_PRICE_IN in df_ts.columns
                        and COL_PRICE_OUT in df_ts.columns
                    ):
                        # Das simultane Volumen ist das Minimum aus Import und Export in diesen Stunden
                        overlap_volume = np.minimum(
                            df_ts.loc[mask, COL_IMPORT], df_ts.loc[mask, COL_EXPORT]
                        )

                        # Die Preisdifferenz (Verkaufspreis minus Kaufpreis)
                        price_diff = (
                            df_ts.loc[mask, COL_PRICE_OUT]
                            - df_ts.loc[mask, COL_PRICE_IN]
                        )

                        # Profit für diese Stunden aufsummieren
                        profit = (overlap_volume * price_diff).sum()
                        row_profit[reg_case] = round(profit, 2)
                    else:
                        row_profit[reg_case] = 0.0
                else:
                    row_hours[reg_case] = "N/A"
                    row_profit[reg_case] = "N/A"

            results_hours.append(row_hours)
            results_profit.append(row_profit)

        except Exception as e:
            print(f"Fehler beim Laden von {sens_key}: {e}")

    # DataFrames erstellen
    df_hours = pd.DataFrame(results_hours)
    df_profit = pd.DataFrame(results_profit)

    if not df_hours.empty:
        df_hours.set_index("Scenario", inplace=True)
        df_profit.set_index("Scenario", inplace=True)

        # Im Terminal ausgeben
        print("\n" + "=" * 60)
        print("STUNDEN MIT GLEICHZEITIGEM IMPORT & EXPORT")
        print("=" * 60)
        print(df_hours.to_string())

        print("\n" + "=" * 60)
        print("ARBITRAGE-GEWINN DURCH GLEICHZEITIGEN FLUSS (EUR)")
        print("=" * 60)
        print(df_profit.to_string())
        print("=" * 60)

        # Als HTML abspeichern
        os.makedirs(out_dir, exist_ok=True)
        html_path = os.path.join(out_dir, "Arbitrage_Analysis.html")

        html_content = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
    body {{ font-family: Arial, sans-serif; background-color: white; padding: 20px; }}
    h2 {{ color: #333; }}
    table {{ border-collapse: collapse; width: 100%; max-width: 1000px; margin-bottom: 40px; font-size: 14px; }}
    th, td {{ border: 1px solid #ddd; padding: 8px 12px; text-align: right; }}
    th {{ background-color: #d1eaf5; font-weight: bold; text-align: center; }}
    th:first-child, td:first-child {{ text-align: left; background-color: #f9f9f9; font-weight: bold; }}
</style>
</head>
<body>
    <h2>1. Anzahl der Stunden mit gleichzeitigem Import & Export</h2>
    {df_hours.to_html(classes="table")}
    
    <h2>2. Daraus resultierender Arbitrage-Gewinn (in EUR)</h2>
    {df_profit.to_html(classes="table")}
</body>
</html>
"""
        with open(html_path, "w", encoding="utf-8") as f:
            f.write(html_content)

    return df_hours, df_profit


if __name__ == "__main__":
    analyze_simultaneous_flows()
