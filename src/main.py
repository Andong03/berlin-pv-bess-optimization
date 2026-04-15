# src/main.py

import time
import numpy as np
import pandas as pd
import config as cfgmod

from load_solar import load_solar
from load_weather import load_weather
from pv_generation import compute_pv_generation
from load_demand import load_demand
from full_df_hourly import build_df_hourly
from load_prices import load_prices_2025

from kpi_universal import compute_kpi_and_npv

from battery_optimization2 import run_optimization_scenarios2
from visualisation_bat_opt import create_battery_overview
from save_parameter_table import save_combined_results_table


def run_scenario(location, scenario: str) -> dict:
    # 1. Config für dieses Szenario laden
    cfg = cfgmod.get_config(location, scenario)

    # 2. Data laden
    print(f"\nLade Basisdaten für Szenario: {scenario}...")
    solar = load_solar(cfg["path_solar"], cfg["year"])
    weather = load_weather(cfg["path_weather"], cfg["year"])
    spotprice = load_prices_2025(cfg["path_spot_prices"])
    demand = load_demand(
        year=cfg["year"],
        annual_kwh=cfg["annual_kwh"],
        profile=cfg["profile"],
        tz=cfg["tz"],
    )

    # PV-Erzeugung berechnen (wird für H-PV und H-PV-B genutzt)
    generation_pv = compute_pv_generation(
        solar,
        weather,
        lat=cfg["lat"],
        lon=cfg["lon"],
        tz=cfg["tz"],
        tilt_deg=cfg["tilt_deg"],
        azimuth_deg=cfg["azimuth_deg"],
        dc_kwp=cfg["dc_kwp"],
        ac_kw=cfg["ac_kw"],
        gamma_pdc=cfg["gamma_pdc"],
        wind_speed_mps=cfg["wind_speed_mps"],
    )
    # Null-Erzeugung für reinen Haushalt
    generation_zero = pd.DataFrame({"generation": 0.0}, index=demand.index)

    kpi_summary_list = []

    # ==========================================
    # CASE 1: Nur Haushalt (H) -> NUR 1x RECHNEN
    # ==========================================
    print("-> Rechne Technical Case: Haushalt (ohne PV)")
    cfg["pv_enabled"] = False
    cfg["battery_enabled"] = False

    # Zuerst das DataFrame bauen (Hier synchronisiert Pandas die Längen, z.B. auf 8759)
    df_h = build_df_hourly(spotprice, demand, generation_zero)

    # Physik analytisch berechnen (Import = Demand, Export = 0)
    df_h["grid_import"] = df_h["demand"]
    df_h["grid_export"] = 0.0

    # ---------------------------------------------------------
    # NEU: Preis-Vektoren aus dem synchronisierten DataFrame erstellen!
    # ---------------------------------------------------------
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

    # Hier läuft der Pyomo-Solver, der das DataFrame mit Batterie-Physik füllt
    results_dict = run_optimization_scenarios2(df_hpvb, cfg)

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
    create_battery_overview(results_dict, summary_df_full, cfg)
    save_combined_results_table(summary_df_full, cfg)

    # ==========================================
    # ZUSATZ-ANALYSE: Staatliche Förderkosten (EEG-Konto)
    # ==========================================
    fixed_price = float(cfg.get("feed_in_price_eur_per_kwh", 0.0778))

    # 1. EEG-Saldo für H-PV (ohne Batterie)
    # Positiv = Staat zahlt drauf; Negativ = Staat macht Gewinn
    diff_hpv = fixed_price - df_hpv["spotprice"]
    subsidy_hpv = (diff_hpv * df_hpv["grid_export"]).sum()

    # 2. EEG-Saldo für H-PV-B (mit Batterie)
    df_hpvb_fixed = results_dict["fixed"]
    diff_hpvb = fixed_price - df_hpvb_fixed["spotprice"]
    subsidy_hpvb = (diff_hpvb * df_hpvb_fixed["grid_export"]).sum()

    print("\n" + "=" * 50)
    print("🚦 ANALYSE: BELASTUNG DES EEG-KONTOS (Förderkosten)")
    print("=" * 50)
    print(f"Garantierte Einspeisevergütung: {fixed_price*100:.2f} ct/kWh")
    print(f"H-PV   (ohne Batterie): {subsidy_hpv:,.2f} € pro Jahr")
    print(f"H-PV-B (mit Batterie) : {subsidy_hpvb:,.2f} € pro Jahr")

    # Auswertung: Hilft die Batterie dem Staat?
    ersparnis = subsidy_hpv - subsidy_hpvb
    if ersparnis > 0:
        print(
            f"-> Durch die Heimspeicher-Batterie entlastet das System das EEG-Konto um {ersparnis:,.2f} €!"
        )
    else:
        print(
            f"-> Die Heimspeicher-Batterie belastet das EEG-Konto um {-ersparnis:,.2f} € MEHR."
        )
    print("=" * 50 + "\n")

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

    # # TESTEINNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNN
    # # Parameter
    # target_year = 2024
    # node = "DLAP_PGAE-APND"

    # # 1. Daten holen
    # df_prices = get_caiso_data(target_year, node)

    # # 2. CSV Export
    # output_file = f"caiso_prices_{node}_{target_year}.csv"
    # df_prices.to_csv(output_file, index=False)
    # print(f"Daten in {output_file} gespeichert.")

    # 3. Visualisierung aufrufen
    # plot_prices(df_prices, node)
    ###################################################

    # solar = load_solar_2025("data/produkt_st_stunde_19451231_20251231_03987.txt")
    # wheather = load_weather_2025("data/produkt_tu_stunde_20240731_20260131_04300.txt")

    # pv = compute_pv_generation(solar, wheather)

    # # pv ist dein DataFrame aus der Funktion (Index = DatetimeIndex)
    # # 1) Monatlicher Durchschnitt (kW)
    # pv_month = pv["generation"].resample("MS").mean()

    # # 2) Einzelmonate (alle Stundenwerte)
    # pv_jan = pv.loc["2025-01", "generation"]
    # pv_apr = pv.loc["2025-04", "generation"]
    # pv_jun = pv.loc["2025-06", "generation"]

    # fig, axes = plt.subplots(2, 2, figsize=(12, 8))

    # # oben links: Monatsmittel
    # pv_month.plot(ax=axes[0, 0])
    # axes[0, 0].set_title("Monthly mean PV AC power (kW) - 2025")
    # axes[0, 0].set_xlabel("Month")
    # axes[0, 0].set_ylabel("kW")

    # # oben rechts: Januar
    # pv_jan.plot(ax=axes[0, 1])
    # axes[0, 1].set_title("PV AC power (kW) - January 2025")
    # axes[0, 1].set_xlabel("Time")
    # axes[0, 1].set_ylabel("kW")

    # # unten links: April
    # pv_apr.plot(ax=axes[1, 0])
    # axes[1, 0].set_title("PV AC power (kW) - April 2025")
    # axes[1, 0].set_xlabel("Time")
    # axes[1, 0].set_ylabel("kW")

    # # unten rechts: Juni
    # pv_jun.plot(ax=axes[1, 1])
    # axes[1, 1].set_title("PV AC power (kW) - June 2025")
    # axes[1, 1].set_xlabel("Time")
    # axes[1, 1].set_ylabel("kW")

    # plt.tight_layout()
    # plt.show()

    # print(pv["generation"].max())
    # print(pv.loc["2025-01", "generation"].gt(0.1).sum())

    # pv.loc["2025-01-13":"2025-01-14", "generation"].plot()
    # plt.show()

    # d = solar.loc["2025-01-10":"2025-01-20"]

    # d[["global_irr", "diffuse_irr"]].plot()
    # plt.title("Solar inputs (W/m²) 13–14 Jan 2025")
    # plt.ylabel("W/m²")
    # plt.show()

    # print("max global_irr:", d["global_irr"].max())
    # print("max diffuse_irr:", d["diffuse_irr"].max())


if __name__ == "__main__":
    main()
