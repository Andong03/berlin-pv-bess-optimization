# src/main.py

from load_solar import load_solar_2025
from load_weather import load_weather_2025
from pv_generation import compute_pv_generation
from load_demand import load_demand_2025
from net_flow import net_flow_calculation
from npv_calculation import compute_npv_from_hourly_df

import config as cfgmod


def run_scenario(scenario_name: str) -> dict:
    cfg = cfgmod.get_config(scenario_name)

    # 1) Load inputs
    solar = load_solar_2025(cfg["path_solar"])
    weather = load_weather_2025(cfg["path_weather"])

    # 2) PV + demand
    pv = compute_pv_generation(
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

    # 3) Hourly costs / net flow
    df = net_flow_calculation(
        pv,
        demand,
        power_price=cfg["power_price_eur_per_kwh"],
        eeg=cfg["eeg_fit_eur_per_kwh"],
    )

    # 4) NPV (repeat 2025 for all years)
    res = compute_npv_from_hourly_df(
        df,
        capex=cfg["capex_eur"],
        opex_rate=cfg["opex_rate"],
        discount_rate=cfg["discount_rate"],
        years=cfg["years"],
    )

    # 5) Add a few scenario-level KPIs
    annual_pv_kwh = float(pv["pv_ac_kw"].sum())
    annual_load_kwh = float(demand["load_kw"].sum())

    out = {
        "scenario": scenario_name,
        "annual_pv_kwh": annual_pv_kwh,
        "annual_load_kwh": annual_load_kwh,
        **res,
    }
    return out


def main():
    # run one scenario
    scenario_name = "different interest"
    out = run_scenario(scenario_name)

    print("=== Scenario ===", out["scenario"])
    print("Annual PV (kWh):", round(out["annual_pv_kwh"], 1))
    print("Annual load (kWh):", round(out["annual_load_kwh"], 1))
    print("Annual baseline cost (EUR):", round(out["annual_baseline_cost_eur"], 2))
    print(
        "Annual cost with PV + OPEX (EUR):",
        round(out["annual_with_pv_cost_eur"] + out["annual_opex_eur"], 2),
    )
    print("Annual net savings (EUR):", round(out["annual_net_savings_eur"], 2))
    print("NPV (EUR):", round(out["npv_eur"], 2))
    print("PV baseline costs (EUR):", round(out["baseline_pv_costs_eur"], 2))


if __name__ == "__main__":
    main()
