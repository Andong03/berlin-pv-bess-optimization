# src/main.py

import sys
import os

# Fügt das Projekt-Hauptverzeichnis zum Python-Pfad hinzu, damit alle Module gefunden werden
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import time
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

# Optimization and calculation files
from battery_optimization import run_optimization_scenarios
from kpi_universal import compute_kpi_and_npv

# Visualization and output files
from visualisations.create_master_dashboard import create_master_dashboard
from visualisations.configurations import create_config_table
from visualisations.overview import create_S_F_0_table
from visualisations.battary_behaviour import save_battery_analysis
from visualisations.energy_balance import create_monthly_energy_balance
from visualisations.dashboard import create_random_graphs


def run_scenario(location, scenario: str) -> dict:
    # 1. Config für dieses Szenario laden
    cfg = cfgmod.get_config(location, scenario)

    # 2. Data laden
    spotprice = load_prices(cfg["path_spot_prices"])
    demand = load_demand(cfg)
    solar = load_solar(cfg["path_solar"])
    temperature = load_temperature(cfg["path_temperature"])

    # Preprocess and combine data
    df = preprocess_data(spotprice, demand, solar, temperature, cfg["year"])
    # add PV generation to df
    df = compute_pv_generation(df, cfg)

    # Prepare price vectors for optimization scenarios
    T_aligned = len(df)
    vec_fixed = np.full(T_aligned, float(cfg.get("feed_in_price_eur_per_kwh", 0.0778)))
    vec_zero = np.zeros(T_aligned, dtype=float)
    vec_spot = df["spotprice"].to_numpy(dtype=float)
    price_scenarios = {"fixed": vec_fixed, "spot": vec_spot, "zero": vec_zero}

    kpi_summary_list = []

    print("Calculating different technical cases and scenarios...")
    # ==========================================
    # CASE 1: Nur Haushalt (H)
    # ==========================================
    cfg["pv_enabled"] = False
    cfg["battery_enabled"] = False

    # Fill in df_h with default values (no optimization, no PV generation)
    df_h = df.copy()
    df_h["generation"] = 0.0
    df_h["grid_import"] = df_h["demand"]
    df_h["grid_export"] = 0.0

    # KPI_calculation for H (no PV, no battery)
    kpi_h = compute_kpi_and_npv(df_h, cfg, vec_zero, label="H (Nur Haushalt)")
    kpi_summary_list.append(kpi_h)

    # ==========================================
    # CASE 2: Haushalt + PV (H-PV) -> 3x RECHNEN
    # ==========================================
    cfg["pv_enabled"] = True

    # Fill in df_hpv with calculated values (no optimization, but PV generation)
    df_hpv = df.copy()
    df_hpv["grid_import"] = np.maximum(0, df_hpv["demand"] - df_hpv["generation"])
    df_hpv["grid_export"] = np.maximum(0, df_hpv["generation"] - df_hpv["demand"])

    # KPI_calculation for HPV (PV, no battery)
    for s_name, price_vec in price_scenarios.items():
        kpi = compute_kpi_and_npv(df_hpv, cfg, price_vec, label=f"H-PV_{s_name}")
        kpi_summary_list.append(kpi)

    # ==========================================
    # CASE 3: Haushalt + PV + Batterie (H-PV-B)
    # ==========================================
    cfg["battery_enabled"] = True
    df_hpvb = df.copy()

    # BEISPIEL: Dynamischer Importpreis (z.B. Spotpreis + Netzentgelte)
    # import_vec = df_hpvb["spotprice"].to_numpy() + 0.15

    # Aufruf mit übergebenem Importvektor (None = greift auf Config Fixpreis zurück)
    results_dict = run_optimization_scenarios(df_hpvb, cfg, import_price_vector=None)

    # Finanzen auswerten
    for s_name, df_result in results_dict.items():
        kpi = compute_kpi_and_npv(df_result, cfg, price_scenarios[s_name], label=s_name)
        kpi_summary_list.append(kpi)

    # ==========================================
    # 4. Ergebnisse zusammenführen
    # ==========================================
    summary_df_full = pd.DataFrame(kpi_summary_list).set_index("Technical Case")

    # Visualisierungen aufrufen
    print("Creating dashboards and Tables...")
    create_S_F_0_table(summary_df_full, cfg)
    create_config_table(cfg)
    save_battery_analysis(results_dict, summary_df_full)
    create_monthly_energy_balance(results_dict, df)
    create_random_graphs(df, cfg)

    # 2. Liste deiner bereits generierten HTML-Dateien im dashboard_files Ordner
    my_plots = [
        "S_F_0_results.html",
        "System_Config.html",
        "Battery_Analysis.html",
        "Monthly_Energy_Balance.html",
        "random_graphen.html",
    ]

    # 3. Master Dashboard bauen
    create_master_dashboard(my_plots, cfg, location, scenario)

    return {
        "scenario_name": scenario,  # Das ist das globale Szenario aus der Config
        "kpi_full": summary_df_full,
        "timeseries_battery": results_dict,
    }


def main():
    t0 = time.perf_counter()

    # SZENARIO DEFINITION
    scenario = "Standard Household"
    location = "Berlin"

    out = run_scenario(location, scenario)

    t1 = time.perf_counter()
    print(f"✅ Gesamtlaufzeit: {t1 - t0:.3f} s")


if __name__ == "__main__":
    main()
