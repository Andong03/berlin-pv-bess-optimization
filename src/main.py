# src/main.py
import os
import time
import pickle
import numpy as np
import pandas as pd

import config as cfgmod

# Data load pipeline files
from data_loading.load_solar import load_solar
from data_loading.load_temperature import load_temperature
from data_loading.load_demand import load_demand
from data_loading.load_prices import load_prices
from data_loading.pv_generation import compute_pv_generation
from data_loading.data_preprocessing import preprocess_data

# Price sensitivity processing
from price_sensitivity import apply_price_sensitivity

# Optimization and calculation files
from battery_optimization import run_optimization_scenarios
from kpi_universal import run_kpi_scenarios  # add_delta_kpis


def run_simulation(
    location, hardware_case: str, sensitivity_case: str, use_cache: bool = True
) -> dict:

    # 1. Config laden
    cfg = cfgmod.get_config(hardware_case)

    # 2. Sensitivitäts-Parameter abrufen
    if sensitivity_case not in cfgmod.SENSITIVITIES:
        raise KeyError(f"Unknown sensitivity '{sensitivity_case}'.")
    sens_params = cfgmod.SENSITIVITIES[sensitivity_case]

    # Pfad für die Cache-Datei
    cache_dir = "results_cache"
    os.makedirs(cache_dir, exist_ok=True)
    cache_file = os.path.join(
        cache_dir, f"cache_{hardware_case}_{sensitivity_case}.pkl"
    )

    # ==========================================
    # CACHE CHECK
    # ==========================================
    if use_cache and os.path.exists(cache_file):
        print(f"--- Lade Cache: {cache_file} ---")
        with open(cache_file, "rb") as f:
            df, results_dict = pickle.load(f)
        _, cfg["power_price_eur_per_kwh"] = apply_price_sensitivity(
            df, cfg, sens_params, cfg.get("power_price_eur_per_kwh")
        )
    else:
        print(f"--- Berechne neu: [{hardware_case} | {sensitivity_case}] ---")
        spotprice = load_prices(cfg["path_spot_prices"])
        demand = load_demand(cfg)
        solar = load_solar(cfg["path_solar"])
        temperature = load_temperature(cfg["path_temperature"])

        df = preprocess_data(spotprice, demand, solar, temperature, cfg["year"])
        df = compute_pv_generation(df, cfg)

        # Sensitivität anwenden (Spotpreis UND fixen Strompreis anpassen)
        df["spotprice"], cfg["power_price_eur_per_kwh"] = apply_price_sensitivity(
            df, cfg, sens_params, cfg.get("power_price_eur_per_kwh")
        )
        print(
            f"[{sensitivity_case}] power_price_eur_per_kwh = {cfg['power_price_eur_per_kwh']:.4f}"
        )

    # ==========================================
    # REGULATION CASES
    # ==========================================
    T_aligned = len(df)
    import_fix = np.full(T_aligned, float(cfg.get("power_price_eur_per_kwh", 0.37)))
    export_fix = np.full(T_aligned, float(cfg.get("feed_in_price_eur_per_kwh", 0.0778)))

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
    # OPTIMIERUNG
    # ==========================================
    if not (use_cache and os.path.exists(cache_file)):
        results_dict = run_optimization_scenarios(df, cfg, regulation_cases)
        with open(cache_file, "wb") as f:
            pickle.dump((df, results_dict), f)

    # ==========================================
    # KPIs
    # ==========================================
    kpi_summary_list = run_kpi_scenarios(results_dict, cfg, regulation_cases)
    summary_df_full = pd.DataFrame(kpi_summary_list).set_index("Regulation Case")
    # print(summary_df_full)
    # ==========================================
    # VISUALISIERUNGEN (Vorerst deaktiviert)
    # ==========================================
    # from visualisations.website import build_website

    # scenario_title = f"{hardware_case} | {sensitivity_case}"
    # build_website(
    #     location=location,
    #     summary_df_full=summary_df_full,
    #     cfg=cfg,
    #     df=df,
    #     scenario_title=scenario_title,
    #     results_dict=results_dict,
    # )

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

    # ====================================================
    # MODUS-STEUERUNG: Hier bestimmst du, was läuft!
    # Aktiviere durch Auskommentieren genau einen Modus:
    # ====================================================
    run_mode = "standard"  # Nur das Base-Szenario
    # run_mode = "sweep_dp"  # Nur DP (Absoluter Preis)
    # run_mode = "sweep_alpha"    # Nur Alpha (Volatilität)
    # run_mode = "sweep_gamma"    # Nur Gamma (Kannibalisierung)
    # run_mode = "sweep_all"  # Alle 3 Sweeps hintereinander

    if run_mode == "standard":
        sensitivities_to_run = ["Base"]
    elif run_mode == "sweep_dp":
        sensitivities_to_run = [
            k for k in cfgmod.SENSITIVITIES.keys() if k.startswith("Sweep_DP_")
        ]
    elif run_mode == "sweep_alpha":
        sensitivities_to_run = [
            k for k in cfgmod.SENSITIVITIES.keys() if k.startswith("Sweep_Alpha_")
        ]
    elif run_mode == "sweep_gamma":
        sensitivities_to_run = [
            k for k in cfgmod.SENSITIVITIES.keys() if k.startswith("Sweep_Gamma_")
        ]
    elif run_mode == "sweep_all":
        sensitivities_to_run = [
            k for k in cfgmod.SENSITIVITIES.keys() if k.startswith("Sweep_")
        ]
    else:
        sensitivities_to_run = []

    print(
        f"\nStarte Batch-Lauf. Modus: '{run_mode}', Anzahl Runs: {len(sensitivities_to_run)}\n"
        + "=" * 50
    )

    all_results = {}

    for i, sens in enumerate(sensitivities_to_run, 1):
        print(f"[{i}/{len(sensitivities_to_run)}] Bearbeite: {sens}")
        # use_cache=True greift sofort auf fertige PKL-Dateien zu!
        out = run_simulation(location, hardware_case, sens, use_cache=True)
        all_results[sens] = out

    # all_results = add_delta_kpis(all_results)

    # Visualisation (Auskommentiert für Batch-Runs)
    from visualisations.sensitivities_all import build_sensitivity_dashboard

    # from visualisations.sens_sim_im_ex import analyze_simultaneous_flows

    build_sensitivity_dashboard()
    # analyze_simultaneous_flows()  # Diese Funktion analysiert die 1D-Sweeps auf gleichzeitigen Import/Export

    t1 = time.perf_counter()
    print(f"\nGesamtlaufzeit: {t1 - t0:.3f} s")


if __name__ == "__main__":
    main()
