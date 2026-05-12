# src/battery_optimization.py

from __future__ import annotations
import numpy as np
import pandas as pd
import pyomo.environ as pyo


def run_optimization_scenarios(
    df_all: pd.DataFrame, config: dict, price_scenarios: dict
) -> dict[str, pd.DataFrame]:
    """
    Nimmt ein Dictionary der Form:
    { "Szenario_case": {"import": np.ndarray, "export": np.ndarray} }
    und rechnet alle Fälle nacheinander durch.
    """
    results = {}

    for case, vectors in price_scenarios.items():
        df_res = optimize_battery_dispatch(
            df_all,
            config,
            import_price_vector=vectors["import"],
            export_price_vector=vectors["export"],
        )
        df_res["scenario"] = case
        results[case] = df_res

    return results


def optimize_battery_dispatch(
    df_all: pd.DataFrame,
    config: dict,
    import_price_vector: np.ndarray,
    export_price_vector: np.ndarray,
) -> pd.DataFrame:
    df = df_all.copy()
    T = len(df)

    # --- Parameter ---
    eta_ch = float(config["batt_eta_ch"])
    eta_dis = float(config["batt_eta_dis"])
    P_ch_max = float(config["batt_P_ch_max_kw"])
    P_dis_max = float(config["batt_P_dis_max_kw"])
    P_grid_max = float(config.get("grid_power_limit_kw", 30.0))
    soc_min = float(config.get("batt_soc_min_frac", 0.10))  # NEU
    soc_max = float(config.get("batt_soc_max_frac", 0.90))

    # --- Curtailment Parameter ---
    pv_capacity_kw = float(config.get("dc_kwp", 10.0))
    # Default is 1.0 (100% allowed, no curtailment). Set to 0.6 in config for 60% rule.
    feed_in_limit_factor = float(config.get("feed_in_limit_factor", 1.0))
    export_limit = min(P_grid_max, pv_capacity_kw * feed_in_limit_factor)

    # --- Annuitätenberechnung (CAPEX) ---
    capex_per_kwh = float(config.get("batt_capex_per_kwh", 500.0))
    n = float(config.get("batt_lifetime_years", 10.0))
    i = float(config.get("discount_rate", 0.03))

    # Capital Recovery Factor (CRF)
    if i > 0:
        crf = (i * (1 + i) ** n) / ((1 + i) ** n - 1)
    else:
        crf = 1 / n

    # Jährliche Kosten pro kWh Kapazität
    annual_cost_per_kwh = capex_per_kwh * crf
    # Anteilige Kosten für den Simulationszeitraum
    cost_per_kwh_sim = annual_cost_per_kwh * (T / 8760)

    # --- Preisvektoren ---
    price_buy = import_price_vector
    price_sell = export_price_vector

    load = df["demand"].to_numpy(dtype=float)
    pv = df["generation"].to_numpy(dtype=float)

    # --- Pyomo Modell ---
    m = pyo.ConcreteModel()
    m.T = pyo.RangeSet(0, T - 1)

    m.E_max = pyo.Var(
        domain=pyo.NonNegativeReals, bounds=(0, config.get("max_batt_limit_kwh", 50))
    )

    m.grid_import = pyo.Var(m.T, domain=pyo.NonNegativeReals, bounds=(0, P_grid_max))
    m.grid_export = pyo.Var(m.T, domain=pyo.NonNegativeReals, bounds=(0, export_limit))
    m.charge = pyo.Var(m.T, domain=pyo.NonNegativeReals, bounds=(0, P_ch_max))
    m.discharge = pyo.Var(m.T, domain=pyo.NonNegativeReals, bounds=(0, P_dis_max))
    m.soc = pyo.Var(m.T, domain=pyo.NonNegativeReals)
    m.soc_end = pyo.Var(domain=pyo.NonNegativeReals)
    m.curtailment = pyo.Var(m.T, domain=pyo.NonNegativeReals)

    # Constraints

    # Curtailment darf die PV-Generation nicht überschreiten
    def curtailment_limit_rule(m, t):
        return m.curtailment[t] <= pv[t]

    m.curtailment_limit = pyo.Constraint(m.T, rule=curtailment_limit_rule)

    def balance_rule(m, t):
        # Source = Sink (Eingänge = Ausgänge + Verluste durch Curtailment)
        return (
            pv[t] + m.grid_import[t] + m.discharge[t]
            == load[t] + m.grid_export[t] + m.charge[t] + m.curtailment[t]
        )

    m.balance = pyo.Constraint(m.T, rule=balance_rule)

    def soc_max_rule(m, t):
        return m.soc[t] <= m.E_max * soc_max

    m.soc_max_limit = pyo.Constraint(m.T, rule=soc_max_rule)

    def soc_min_rule(m, t):
        return m.soc[t] >= m.E_max * soc_min

    m.soc_min_limit = pyo.Constraint(m.T, rule=soc_min_rule)

    m.soc_init = pyo.Constraint(expr=m.soc[0] == m.soc_end)

    def soc_dyn_rule(m, t):
        if t == 0:
            return pyo.Constraint.Skip
        return (
            m.soc[t]
            == m.soc[t - 1]
            + eta_ch * m.charge[t - 1]
            - (1 / eta_dis) * m.discharge[t - 1]
        )

    m.soc_dyn = pyo.Constraint(m.T, rule=soc_dyn_rule)

    m.soc_end_def = pyo.Constraint(
        expr=m.soc_end
        == m.soc[T - 1] + eta_ch * m.charge[T - 1] - (1 / eta_dis) * m.discharge[T - 1]
    )

    # Zielfunktion
    def obj_rule(m):
        op_cost = sum(
            m.grid_import[t] * price_buy[t] - m.grid_export[t] * price_sell[t]
            for t in m.T
        )
        inv_cost = m.E_max * cost_per_kwh_sim

        # Tiny penalty ensures the solver only curtails when absolutely necessary
        curtailment_penalty = sum(m.curtailment[t] * 0.0001 for t in m.T)

        return op_cost + inv_cost + curtailment_penalty

    m.obj = pyo.Objective(rule=obj_rule, sense=pyo.minimize)

    # Solve
    solver = pyo.SolverFactory(config.get("lp_solver", "highs"))
    solver.solve(m, tee=config.get("solver_tee", False))

    # Results
    df["grid_import"] = np.array([pyo.value(m.grid_import[t]) for t in range(T)])
    df["grid_export"] = np.array([pyo.value(m.grid_export[t]) for t in range(T)])
    df["batt_charge"] = np.array([pyo.value(m.charge[t]) for t in range(T)])
    df["batt_discharge"] = np.array([pyo.value(m.discharge[t]) for t in range(T)])
    df["soc"] = np.array([pyo.value(m.soc[t]) for t in range(T)])
    df["curtailment"] = np.array([pyo.value(m.curtailment[t]) for t in range(T)])
    df["optimized_E_max"] = pyo.value(m.E_max)
    df["used_import_price"] = price_buy
    df["used_export_price"] = price_sell

    return df
