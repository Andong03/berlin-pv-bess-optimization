# src/main.py
import os
import time
import pickle
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

import config as cfgmod

# Data load pipeline files
from data_loading.load_solar import load_solar
from data_loading.load_temperature import load_temperature
from data_loading.load_demand import load_demand
from data_loading.load_prices import load_prices
from data_loading.pv_generation import compute_pv_generation
from data_loading.data_preprocessing import preprocess_data

# Price sensitivity processing (NEU)
from price_sensitivity import apply_price_sensitivity

# Optimization and calculation files
from battery_optimization import run_optimization_scenarios
from kpi_universal import run_kpi_scenarios

# Visualization (NEU - nutzt jetzt die ausgelagerte Datei)
from visualisations.website import build_website


def run_simulation(
    location, hardware_case: str, sensitivity_case: str, use_cache: bool = True
) -> dict:

    # 1. Config für dieses Hardware-Setup laden
    cfg = cfgmod.get_config(hardware_case)

    # 2. Sensitivitäts-Parameter aus der config.py abrufen
    if sensitivity_case not in cfgmod.SENSITIVITIES:
        raise KeyError(
            f"Unknown sensitivity '{sensitivity_case}'. Available: {list(cfgmod.SENSITIVITIES)}"
        )
    sens_params = cfgmod.SENSITIVITIES[sensitivity_case]

    # Pfad für die Cache-Datei definieren
    cache_dir = "results_cache"
    os.makedirs(cache_dir, exist_ok=True)
    cache_file = os.path.join(
        cache_dir, f"cache_{hardware_case}_{sensitivity_case}.pkl"
    )

    # ==========================================
    # CACHE CHECK: Daten laden oder neu berechnen
    # ==========================================
    if use_cache and os.path.exists(cache_file):
        print(f"--- Lade fertiges DataFrame und Ergebnisse aus {cache_file} ---")
        with open(cache_file, "rb") as f:
            df, results_dict = pickle.load(f)
    else:
        print(f"--- Starte Daten-Pipeline [{hardware_case} | {sensitivity_case}] ---")
        # Rohdaten laden und verarbeiten
        spotprice = load_prices(cfg["path_spot_prices"])
        demand = load_demand(cfg)
        solar = load_solar(cfg["path_solar"])
        temperature = load_temperature(cfg["path_temperature"])

        df = preprocess_data(spotprice, demand, solar, temperature, cfg["year"])

        # PV-Generierung hinzufügen
        # cfg["pv_enabled"] = True
        # cfg["battery_enabled"] = True
        df = compute_pv_generation(df, cfg)

        # --- SENSITIVITÄT AUF SPOTPREIS ANWENDEN ---
        df["spotprice"] = apply_price_sensitivity(df, cfg, sens_params)

    # ==========================================
    # REGULATION CASES DEFINIEREN
    # ==========================================
    T_aligned = len(df)
    import_fix = np.full(T_aligned, float(cfg.get("power_price_eur_per_kwh", 0.37)))
    export_fix = np.full(T_aligned, float(cfg.get("feed_in_price_eur_per_kwh", 0.0778)))

    # Der veränderte Spotpreis dient als neue Basis
    spot_vector = df["spotprice"].to_numpy(dtype=float)
    x_cent = float(cfg.get("grid_fee_eur_per_kwh", 0.23))
    import_spot_plus_x = spot_vector + x_cent

    regulation_cases = {
        "A: Fixed Reference": {"import": import_fix, "export": export_fix},
        "B: Dynamic Import": {"import": import_spot_plus_x, "export": export_fix},
        "C: Dynamic Export": {"import": import_fix, "export": spot_vector},
        "D: Full Market": {"import": import_spot_plus_x, "export": spot_vector},
    }

    # ==========================================
    # OPTIMIERUNG (Nur wenn Cache nicht greift)
    # ==========================================
    if not (use_cache and os.path.exists(cache_file)):
        print("Berechne Optimierung unter den 4 verschiedenen Regulierungen...")
        results_dict = run_optimization_scenarios(df, cfg, regulation_cases)

        with open(cache_file, "wb") as f:
            pickle.dump((df, results_dict), f)
        print(f"--- Daten und Ergebnisse in {cache_file} gespeichert ---")

    # ==========================================
    # FINANZEN (KPIs) AUSWERTEN
    # ==========================================
    kpi_summary_list = run_kpi_scenarios(results_dict, cfg, regulation_cases)
    summary_df_full = pd.DataFrame(kpi_summary_list).set_index("Regulation Case")

    # ==========================================
    # VISUALISIERUNGEN (ausgelagert in build_website.py)
    # ==========================================
    scenario_title = f"{hardware_case} | {sensitivity_case}"

    build_website(
        location=location,
        summary_df_full=summary_df_full,
        cfg=cfg,
        results_dict=results_dict,
        df=df,
        scenario_title=scenario_title,
    )

    def find_volatile_negative_price_events(
        df, spot_col="spotprice", neg_threshold=-0.02, top_n=10
    ):
        """
        Finds days with highly fluctuating spot prices that also feature
        significant negative prices.
        """
        # 1. Ensure the index is a datetime object
        if not pd.api.types.is_datetime64_any_dtype(df.index):
            df.index = pd.to_datetime(df.index)

        # 2. Group by day and calculate the minimum and maximum prices
        daily_metrics = df.groupby(df.index.date)[spot_col].agg(["min", "max"]).copy()

        # 3. Calculate the daily spread as a measure of fluctuation
        daily_metrics["spread"] = daily_metrics["max"] - daily_metrics["min"]

        # 4. Filter for days where the price drops at or below the negative threshold
        # (e.g., below -2.0 ct/kWh)
        daily_metrics = daily_metrics[daily_metrics["min"] <= neg_threshold].copy()

        # 5. Sort by the largest spread to find the most volatile days
        top_events = daily_metrics.sort_values(by="spread", ascending=False).head(top_n)

        return top_events

    # top_negative_days = find_volatile_negative_price_events(
    #     df, spot_col="spotprice", neg_threshold=-0.05, top_n=5
    # )
    # print(top_negative_days)

    return {
        "hardware_case": hardware_case,
        "sensitivity_case": sensitivity_case,
        "kpi_full": summary_df_full,
        "timeseries_battery": results_dict,
    }


def main():
    t0 = time.perf_counter()

    location = "Berlin"  # Aktuell wird die Location nicht genutzt
    hardware_case = "Standard Household"

    # Hier legst du fest, welche Sensitivitäten im Batch-Run durchgerechnet werden sollen
    sensitivities_to_run = ["Base"]

    all_results = {}

    for sens in sensitivities_to_run:

        print(f"STARTE SIMULATION: {hardware_case} | {sens}")
        # use_cache=True greift sofort auf fertige PKL-Dateien zu,
        # falls die Kombination aus Hardware + Sensitivität schon mal gerechnet wurde!
        out = run_simulation(location, hardware_case, sens, use_cache=True)
        all_results[sens] = out

    t1 = time.perf_counter()
    print(f"\nGesamtlaufzeit: {t1 - t0:.3f} s")


if __name__ == "__main__":
    main()
