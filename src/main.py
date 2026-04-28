# src/main.py

import time
import numpy as np
import pandas as pd
import config as cfgmod

# Data load pipeline files
from data_loading.load_solar import load_solar
from data_loading.load_weather import load_weather
from data_loading.load_demand import load_demand
from data_loading.load_prices import load_prices
from pv_generation import compute_pv_generation
from full_df_hourly import build_df_hourly

# Optimization and calculation files
from battery_optimization2 import run_optimization_scenarios2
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
    print(f"\nLade Basisdaten für Szenario: {scenario}...")
    solar = load_solar(cfg["path_solar"], cfg["year"])
    weather = load_weather(cfg["path_weather"], cfg["year"])
    spotprice = load_prices(cfg["path_spot_prices"])
    demand = load_demand(cfg)

    # PV-Erzeugung berechnen (wird für H-PV und H-PV-B genutzt)
    generation_pv = compute_pv_generation(solar, weather, cfg)
    # Null-Erzeugung für reinen Haushalt
    generation_zero = pd.DataFrame({"generation": 0.0}, index=demand.index)

    kpi_summary_list = []
    # ==========================================
    # CASE 1: Nur Haushalt (H)
    # ==========================================
    print("-> Rechne Technical Case: Haushalt (ohne PV)")
    cfg["pv_enabled"] = False
    cfg["battery_enabled"] = False

    # Zuerst das DataFrame bauen (Hier synchronisiert Pandas die Längen, z.B. auf 8759)
    df_h = build_df_hourly(spotprice, demand, generation_zero)

    # Physik analytisch berechnen (Import = Demand, Export = 0)
    df_h["grid_import"] = df_h["demand"]
    df_h["grid_export"] = 0.0

    T_aligned = len(df_h)
    vec_fixed = np.full(T_aligned, float(cfg.get("feed_in_price_eur_per_kwh", 0.0778)))
    vec_zero = np.zeros(T_aligned, dtype=float)
    # Wir nehmen den Spotpreis aus df_h, damit er zu 100% die gleiche Länge hat
    vec_spot = df_h["spotprice"].to_numpy(dtype=float)

    price_scenarios = {"fixed": vec_fixed, "spot": vec_spot, "zero": vec_zero}
    # ---------------------------------------------------------

    # Finanzen auswerten (Preisvektor ist egal, da Export = 0 ist. Wir nehmen vec_zero)
    kpi_h = compute_kpi_and_npv(df_h, cfg, vec_zero, label="H (Nur Haushalt)")
    kpi_summary_list.append(kpi_h)

    # ==========================================
    # CASE 2: Haushalt + PV (H-PV) -> 3x RECHNEN
    # ==========================================
    print("-> Rechne Technical Case: Haushalt + PV")
    cfg["pv_enabled"] = True

    df_hpv = build_df_hourly(spotprice, demand, generation_pv)
    df_full_original = df_hpv.copy()
    # Physik analytisch berechnen
    df_hpv["grid_import"] = np.maximum(0, df_hpv["demand"] - df_hpv["generation"])
    df_hpv["grid_export"] = np.maximum(0, df_hpv["generation"] - df_hpv["demand"])

    # Finanzen für die 3 Vergütungsszenarien auswerten
    for s_name, price_vec in price_scenarios.items():
        kpi = compute_kpi_and_npv(df_hpv, cfg, price_vec, label=f"H-PV_{s_name}")
        kpi_summary_list.append(kpi)

    # ==========================================
    # CASE 3: Haushalt + PV + Batterie (H-PV-B)
    # ==========================================
    print("-> Rechne Technical Case: Haushalt + PV + Batterie (Optimierung)")
    cfg["battery_enabled"] = True
    df_hpvb = build_df_hourly(spotprice, demand, generation_pv)

    # BEISPIEL: Dynamischer Importpreis (z.B. Spotpreis + Netzentgelte)
    import_vec = df_hpvb["spotprice"].to_numpy() + 0.15

    # Aufruf mit übergebenem Importvektor (None = greift auf Config Fixpreis zurück)
    results_dict = run_optimization_scenarios2(
        df_hpvb, cfg, import_price_vector=import_vec
    )

    # Hier läuft der Pyomo-Solver, der das DataFrame mit Batterie-Physik füllt
    # results_dict = run_optimization_scenarios2(df_hpvb, cfg)

    # Finanzen auswerten
    for s_name, df_result in results_dict.items():
        kpi = compute_kpi_and_npv(df_result, cfg, price_scenarios[s_name], label=s_name)
        kpi_summary_list.append(kpi)

    # ==========================================
    # 4. Ergebnisse zusammenführen
    # ==========================================
    summary_df_full = pd.DataFrame(kpi_summary_list).set_index("Technical Case")

    # Visualisierungen aufrufen
    print("-> Erstelle Dashboards und Tabellen...")
    create_S_F_0_table(summary_df_full, cfg)
    create_config_table(cfg)
    save_battery_analysis(results_dict, summary_df_full)
    create_monthly_energy_balance(results_dict, df_full_original)
    create_random_graphs(df_full_original, cfg)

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
    print(f"\n=== Gesamtlaufzeit: {t1 - t0:.3f} s ===")


if __name__ == "__main__":
    main()
