from pv_generation import compute_pv_generation
from load_demand import load_demand_2025
from load_solar import load_solar_2025
from load_weather import load_weather_2025

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


def net_flow_calculation(
    pv_generation: pd.DataFrame,
    demand: pd.DataFrame,
    *,
    power_price: float = 0.396,  # EUR/kWh
    eeg: float = 0.0778,  # EUR/kWh
) -> pd.DataFrame:

    # align on common datetime index (keeps DatetimeIndex)
    df = pd.concat(
        [
            pv_generation[["pv_ac_kw"]].rename(columns={"pv_ac_kw": "pv_kw"}),
            demand[["load_kw"]],
        ],
        axis=1,
        join="inner",
    ).sort_index()

    if not isinstance(df.index, pd.DatetimeIndex):
        raise TypeError("Index must be a pandas DatetimeIndex after joining.")

    # fixed price as a column (optional, but convenient)
    df["price_eur_per_kwh"] = float(power_price)

    # hourly: kW == kWh per hour
    df["pv_kwh"] = df["pv_kw"].clip(lower=0)
    df["load_kwh"] = df["load_kw"].clip(lower=0)

    # (1) baseline cost each hour (no PV)
    df["cost_baseline_eur"] = df["load_kwh"] * df["price_eur_per_kwh"]

    # (2) import/export (pv - demand)
    df["net_export_kwh"] = df["pv_kwh"] - df["load_kwh"]
    df["import_kwh"] = (-df["net_export_kwh"]).clip(lower=0)
    df["export_kwh"] = (df["net_export_kwh"]).clip(lower=0)

    # (3) cost each hour with PV + export revenue
    df["cost_with_pv_eur"] = (
        df["import_kwh"] * df["price_eur_per_kwh"] - df["export_kwh"] * eeg
    )

    return df[
        [
            "price_eur_per_kwh",
            "cost_baseline_eur",
            "net_export_kwh",
            "import_kwh",
            "export_kwh",
            "cost_with_pv_eur",
        ]
    ]


###########################

if __name__ == "__main__":

    # 1) Inputs laden
    solar = load_solar_2025("data/produkt_st_stunde_19451231_20251231_03987.txt")
    weather = load_weather_2025("data/produkt_tu_stunde_20240731_20260131_04300.txt")

    # 2) PV berechnen (DataFrame mit pv_ac_kw etc.)
    pv_generation = compute_pv_generation(solar, weather)

    # 3) Demand berechnen (DataFrame mit load_kw)
    demand = load_demand_2025(annual_kwh=3500.0)

    df = net_flow_calculation(pv_generation, demand)

    feb = df.loc["2025-02"]
    jun = df.loc["2025-06"]

    fig, axes = plt.subplots(2, 2, figsize=(12, 8))

    # net export Feb
    feb["net_export_kwh"].plot(ax=axes[0, 0])
    axes[0, 0].set_title("net_export_kwh - Feb 2025")
    axes[0, 0].set_xlabel("Time")
    axes[0, 0].set_ylabel("kWh")

    # net export Jun
    jun["net_export_kwh"].plot(ax=axes[0, 1])
    axes[0, 1].set_title("net_export_kwh - Jun 2025")
    axes[0, 1].set_xlabel("Time")
    axes[0, 1].set_ylabel("kWh")

    # cost with PV Feb
    feb["cost_with_pv_eur"].plot(ax=axes[1, 0])
    axes[1, 0].set_title("cost_with_pv_eur - Feb 2025")
    axes[1, 0].set_xlabel("Time")
    axes[1, 0].set_ylabel("EUR")

    # cost with PV Jun
    jun["cost_with_pv_eur"].plot(ax=axes[1, 1])
    axes[1, 1].set_title("cost_with_pv_eur - Jun 2025")
    axes[1, 1].set_xlabel("Time")
    axes[1, 1].set_ylabel("EUR")

    plt.tight_layout()
    plt.show()
