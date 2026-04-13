from __future__ import annotations

import numpy as np
import pandas as pd
import pyomo.environ as pyo


# Wrapper-Funktion für die szenarien ---
def run_optimization_scenarios(
    df_all: pd.DataFrame, config: dict
) -> dict[str, pd.DataFrame]:
    """
    Runs optimization for three specific scenarios:
    1. 'fixed': Export price is fixed (from config 'feed_in_price_eur_per_kwh').
    2. 'spot': Export price follows the hourly 'spotprice' column.
    3. 'zero': Export price is 0.0 (maximize self-consumption, no grid revenue).
    """
    results = {}
    T = len(df_all)

    # 1. Prepare Price Vectors
    # Scenario Fixed: Array filled with config value
    fixed_val = float(config.get("feed_in_price_eur_per_kwh", 0.0))
    vec_fixed = np.full(T, fixed_val, dtype=float)

    # Scenario Spot: The actual spot price column
    vec_spot = df_all["spotprice"].to_numpy(dtype=float)

    # Scenario Zero: Array filled with 0.0
    vec_zero = np.full(T, 0.0, dtype=float)

    # 2. Loop through scenarios
    scenarios = {"fixed": vec_fixed, "spot": vec_spot, "zero": vec_zero}

    # print(f"\n--- Starting Optimization for {len(scenarios)} Scenarios ---")

    for name, price_vec in scenarios.items():
        # print(f"Running scenario: '{name}'...")
        # Call the main function with the specific price vector
        df_res = optimize_battery_dispatch(
            df_all, config, export_price_vector=price_vec
        )

        # Add scenario tag for later analysis
        df_res["scenario"] = name
        results[name] = df_res

    return results


# --- MODIFIZIERT: Deine Original-Funktion mit Vector-Support ---
def optimize_battery_dispatch(
    df_all: pd.DataFrame,
    config: dict,
    export_price_vector: np.ndarray | None = None,  # NEU: Optionaler Vektor
) -> pd.DataFrame:
    """
    Battery dispatch optimization (LP) with Pyomo.

    Input df_all (hourly):
      columns: spotprice, demand, generation
      index: DatetimeIndex (or convertible)

    Output df_all with added columns:
      grid_import, grid_export, grid_net,
      batt_charge, batt_discharge, soc, soc_end
    """
    # -------------------------------------------------------------------------
    # 1) Parameters (from config)
    # -------------------------------------------------------------------------
    df = df_all.copy()
    T = len(df)
    # Battery
    E_max = float(config["batt_E_max_kwh"])  # kWh
    P_ch_max = float(config["batt_P_ch_max_kw"])  # kW
    P_dis_max = float(config["batt_P_dis_max_kw"])  # kW
    eta_ch = float(config["batt_eta_ch"])  # -
    eta_dis = float(config["batt_eta_dis"])  # -
    soc0 = float(config.get("batt_soc0_kwh", 0.5 * E_max))
    enforce_cycle = bool(config.get("batt_enforce_cycle", True))
    P_grid_max = float(config.get("grid_power_limit_kw", 30.0))

    # Maximium and Minimum charge of the Battery
    soc_min_frac = config.get("soc_min_frac", 0.0)  # e.g. 0.1 -> keep at least 10% SoC
    soc_max_frac = config.get("soc_max_frac", 1.0)  # e.g. 0.9 -> keep at most 90% SoC
    soc_min = soc_min_frac * E_max  # lower SoC bound in kWh
    soc_max = soc_max_frac * E_max  # upper SoC bound in kWh

    # Prices (fixed retail import price)
    fixed_buy = float(config.get("power_price_eur_per_kwh", 0.0))  # €/kWh
    price_buy = np.full(T, fixed_buy, dtype=float)

    # --- GEÄNDERT: Logic for Export Price (Vector vs Scalar) ---
    if export_price_vector is not None:
        # Use the provided vector (Spot or Zero)
        price_sell = export_price_vector
    else:
        # Fallback: Use config value, but convert to Array for consistency
        val_sell = float(config.get("feed_in_price_eur_per_kwh", 0.0))  # €/kWh
        price_sell = np.full(T, val_sell, dtype=float)

    # Optional cycling cost (recommended > 0.0 to avoid weird LP cycling)
    c_deg = config.get("batt_deg_cost_eur_per_kwh_throughput", 0.0)  # €/kWh on (ch+dis)

    # Time series
    load = df["demand"].to_numpy(dtype=float)  # kW
    pv = df["generation"].to_numpy(dtype=float)  # kW

    # -------------------------------------------------------------------------
    # 2) Build Pyomo LP model (bounded + robust)
    # -------------------------------------------------------------------------
    m = pyo.ConcreteModel("battery_dispatch_lp")
    m.T = pyo.RangeSet(0, T - 1)

    # Grid variables:
    # Use net grid flow (can be +/-) + import/export split to avoid unbounded loops
    m.grid_net = pyo.Var(m.T, domain=pyo.Reals)  # kW (import-export)
    m.grid_import = pyo.Var(m.T, domain=pyo.NonNegativeReals, bounds=(0, P_grid_max))
    m.grid_export = pyo.Var(m.T, domain=pyo.NonNegativeReals, bounds=(0, P_grid_max))

    # Battery variables
    m.charge = pyo.Var(m.T, domain=pyo.NonNegativeReals, bounds=(0, P_ch_max))  # kW
    m.discharge = pyo.Var(m.T, domain=pyo.NonNegativeReals, bounds=(0, P_dis_max))  # kW
    m.soc = pyo.Var(m.T, domain=pyo.NonNegativeReals, bounds=(soc_min, soc_max))  # kWh
    m.soc_end = pyo.Var(domain=pyo.NonNegativeReals, bounds=(soc_min, soc_max))  # kWh

    # -------------------------------------------------------------------------
    # 3) Constraints
    # -------------------------------------------------------------------------

    # (a) Net definition
    def net_def_rule(m, t):
        return m.grid_net[t] == m.grid_import[t] - m.grid_export[t]

    m.net_def = pyo.Constraint(m.T, rule=net_def_rule)

    # (b) Power balance using grid_net:
    # pv + grid_net + discharge = load + charge
    def balance_rule(m, t):
        return pv[t] + m.grid_net[t] + m.discharge[t] == load[t] + m.charge[t]

    m.balance = pyo.Constraint(m.T, rule=balance_rule)

    # (c) SoC initial
    m.soc_init = pyo.Constraint(expr=m.soc[0] == soc0)

    # (d) SoC dynamics for t=1..T-1 (state at start of hour t)
    def soc_dyn_rule(m, t):
        if t == 0:
            return pyo.Constraint.Skip
        return (
            m.soc[t]
            == m.soc[t - 1]
            + eta_ch * m.charge[t - 1]
            - (1.0 / eta_dis) * m.discharge[t - 1]
        )

    m.soc_dyn = pyo.Constraint(m.T, rule=soc_dyn_rule)

    # (e) True end-of-horizon SoC after last hour
    m.soc_end_def = pyo.Constraint(
        expr=m.soc_end
        == m.soc[T - 1]
        + eta_ch * m.charge[T - 1]
        - (1.0 / eta_dis) * m.discharge[T - 1]
    )

    # (f) Optional cycle condition (end equals start)
    if enforce_cycle:
        m.soc_cycle = pyo.Constraint(expr=m.soc_end == soc0)

    # -------------------------------------------------------------------------
    # 4) Objective: minimize import cost - export revenue + optional cycling cost
    # -------------------------------------------------------------------------
    def obj_rule(m):
        buy_cost = sum(price_buy[t] * m.grid_import[t] for t in range(T))
        # GEÄNDERT: Zugriff mit [t], da price_sell jetzt immer ein Array ist
        sell_rev = sum(price_sell[t] * m.grid_export[t] for t in range(T))
        deg_cost = sum(c_deg * (m.charge[t] + m.discharge[t]) for t in range(T))
        return buy_cost - sell_rev + deg_cost

    m.obj = pyo.Objective(rule=obj_rule, sense=pyo.minimize)

    # -------------------------------------------------------------------------
    # 5) Solve
    # -------------------------------------------------------------------------
    solver_name = str(config.get("lp_solver", "highs")).lower()
    solver = pyo.SolverFactory(solver_name)

    res = solver.solve(m, tee=bool(config.get("solver_tee", False)))

    status = res.solver.termination_condition
    print(f"Solver Status: {status}")  # Kurze Status-Ausgabe

    # -------------------------------------------------------------------------
    # 6) Extract results
    # -------------------------------------------------------------------------
    df["grid_import"] = np.array(
        [pyo.value(m.grid_import[t]) for t in range(T)], dtype=float
    )
    df["grid_export"] = np.array(
        [pyo.value(m.grid_export[t]) for t in range(T)], dtype=float
    )
    df["grid_net"] = np.array([pyo.value(m.grid_net[t]) for t in range(T)], dtype=float)

    df["batt_charge"] = np.array(
        [pyo.value(m.charge[t]) for t in range(T)], dtype=float
    )
    df["batt_discharge"] = np.array(
        [pyo.value(m.discharge[t]) for t in range(T)], dtype=float
    )
    df["soc"] = np.array([pyo.value(m.soc[t]) for t in range(T)], dtype=float)
    df["soc_end"] = float(pyo.value(m.soc_end))

    # NEU: Speichern, welcher Preisvektor genutzt wurde (für Plots/Checks)
    df["used_export_price"] = price_sell

    return df
