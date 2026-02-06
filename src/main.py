# src/main.py

from load_solar import load_solar_2025
from load_weather import load_weather_2025
from pv_generation import compute_pv_generation
from load_demand import load_demand_2025
from kpi_calculation import compute_kpi
from full_df_hourly import build_df_hourly
from dashboard import create_overview
from load_prices import load_prices_2025

import config as cfgmod
import matplotlib.pyplot as plt


def run_scenario(scenario_name: str) -> dict:
    cfg = cfgmod.get_config(scenario_name)

    # 1) Load inputs
    solar = load_solar_2025(cfg["path_solar"])
    weather = load_weather_2025(cfg["path_weather"])
    spotprice = load_prices_2025(cfg["path_spot_prices"])

    # 2) PV + demand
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

    demand = load_demand_2025(
        annual_kwh=cfg["annual_kwh"],
        profile=cfg["profile"],
        tz=cfg["tz"],
    )

    df_all = build_df_hourly(spotprice, demand, generation)

    kpi = compute_kpi(df_all, cfg)

    create_overview(df_all, cfg, kpi)

    out = {
        "scenario": scenario_name,
        "data": df_all,
        "kpi": kpi,
    }
    return out


def main():

    # run one scenario

    scenario_name = "S1_fixed_price_no_battery"
    # scenario_name = "Balkonkraftwerk"

    out = run_scenario(scenario_name)

    print("=== Scenario ===", out["scenario"])

    # print(out["data"].head(10))

    print(out["kpi"])


if __name__ == "__main__":
    main()
