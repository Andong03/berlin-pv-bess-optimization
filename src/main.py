from pv_generation import compute_pv_generation
from load_demand import load_demand_2025
from load_solar import load_solar_2025
from load_weather import load_weather_2025
from net_flow import net_flow_calculation
from npv_calculation import compute_npv_from_hourly_df


def main():

    # 1) Inputs laden
    solar = load_solar_2025("data/produkt_st_stunde_19451231_20251231_03987.txt")
    weather = load_weather_2025("data/produkt_tu_stunde_20240731_20260131_04300.txt")

    # 2) PV berechnen (DataFrame mit pv_ac_kw etc.)
    pv_generation = compute_pv_generation(solar, weather)

    # 3) Demand berechnen (DataFrame mit load_kw)
    demand = load_demand_2025(annual_kwh=3500.0)

    df = net_flow_calculation(pv_generation, demand)

    res = compute_npv_from_hourly_df(df)

    print("NPV (EUR):", round(res["npv_eur"], 2))
    print("PV of baseline costs (EUR):", round(res["baseline_pv_costs_eur"], 2))
    print("Annual net savings (EUR):", round(res["annual_net_savings_eur"], 2))


if __name__ == "__main__":
    main()
