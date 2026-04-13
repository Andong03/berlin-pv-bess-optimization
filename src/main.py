# src/main.py

from load_solar import load_solar_2025
from load_weather import load_weather_2025
from pv_generation import compute_pv_generation
from load_demand import load_demand_2025
from kpi_calculation import compute_kpi
from full_df_hourly import build_df_hourly
from dashboard import create_overview
from load_prices import load_prices_2025
from battery_optimization import run_optimization_scenarios
from kpi_bat import compute_kpi_scenarios_battery
from visualisation_bat_opt import create_battery_overview
from test_functions import testing, analyze_arbitrage_opportunities


import config as cfgmod
import matplotlib.pyplot as plt
import pandas as pd
import time


def run_scenario(hardware_case: str, scenario: str) -> dict:
    cfg = cfgmod.get_config(hardware_case, scenario)

    # 1) Load inputs
    solar = load_solar_2025(cfg["path_solar"])
    weather = load_weather_2025(cfg["path_weather"])
    spotprice = load_prices_2025(cfg["path_spot_prices"])

    # 2) PV + demand

    demand = load_demand_2025(
        annual_kwh=cfg["annual_kwh"],
        profile=cfg["profile"],
        tz=cfg["tz"],
    )

    if cfg.get("pv_enabled", False):
        generation = compute_pv_generation(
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
    else:
        # same type/shape as the PV output: a zero series aligned to demand (or prices)
        generation = pd.DataFrame({"generation": 0.0}, index=demand.index)

    df_all = build_df_hourly(spotprice, demand, generation)

    if cfg.get("battery_enabled", False):
        df_all = run_optimization_scenarios(df_all, cfg)
        kpi = compute_kpi_scenarios_battery(df_all, cfg)
        create_battery_overview(df_all, kpi, cfg)
        testing(df_all, cfg)
        analyze_arbitrage_opportunities(df_all["spot"], cfg)
    else:
        kpi = compute_kpi(df_all, cfg)
        create_overview(df_all, cfg, kpi)

    out = {
        "scenario": scenario,
        "case": hardware_case,
        "data": df_all,
        "kpi": kpi,
    }
    return out


def main():
    t0 = time.perf_counter()

    # run one scenario
    hardware_case = "H-PV-B"

    scenario = "Balkonkraftwerk"
    scenario = "Standard Household"

    out = run_scenario(hardware_case, scenario)

    print("=== CASE:", out["case"])
    print("=== Scenario:", out["scenario"])

    t1 = time.perf_counter()  # Ende
    print(f"=== Runtime: {t1 - t0:.3f} s")


if __name__ == "__main__":
    main()
