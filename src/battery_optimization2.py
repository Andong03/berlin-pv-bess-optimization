from __future__ import annotations
import numpy as np
import pandas as pd
import pyomo.environ as pyo


def run_optimization_scenarios2(
    df_all: pd.DataFrame, config: dict, import_price_vector: np.ndarray | None = None
) -> dict[str, pd.DataFrame]:
    results = {}
    T = len(df_all)

    # Export-Preise (wie gehabt)
    fixed_val = float(config.get("feed_in_price_eur_per_kwh", 0.0))
    vec_fixed = np.full(T, fixed_val, dtype=float)
    vec_spot = df_all["spotprice"].to_numpy(dtype=float)
    vec_zero = np.full(T, 0.0, dtype=float)

    scenarios = {"fixed": vec_fixed, "spot": vec_spot, "zero": vec_zero}

    for name, price_vec in scenarios.items():
        df_res = optimize_battery_dispatch2(
            df_all,
            config,
            export_price_vector=price_vec,
            import_price_vector=import_price_vector,
        )
        df_res["scenario"] = name
        results[name] = df_res

    return results


def optimize_battery_dispatch2(
    df_all: pd.DataFrame,
    config: dict,
    export_price_vector: np.ndarray | None = None,
    import_price_vector: np.ndarray | None = None,
) -> pd.DataFrame:
    df = df_all.copy()
    T = len(df)

    # --- Parameter ---
    eta_ch = float(config["batt_eta_ch"])
    eta_dis = float(config["batt_eta_dis"])
    P_ch_max = float(config["batt_P_ch_max_kw"])
    P_dis_max = float(config["batt_P_dis_max_kw"])
    P_grid_max = float(config.get("grid_power_limit_kw", 30.0))

    # --- Annuitätenberechnung (CAPEX) ---
    capex_per_kwh = float(config.get("batt_cape_per_kwh", 500.0))
    n = float(config.get("batt_lifetime_years", 10.0))
    i = float(config.get("discount_rate", 0.03))  # Zins aus Config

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
    if import_price_vector is not None:
        price_buy = import_price_vector
    else:
        price_buy = np.full(
            T, float(config.get("power_price_eur_per_kwh", 0.40)), dtype=float
        )

    price_sell = export_price_vector if export_price_vector is not None else np.zeros(T)

    load = df["demand"].to_numpy(dtype=float)
    pv = df["generation"].to_numpy(dtype=float)

    # --- Pyomo Modell ---
    m = pyo.ConcreteModel()
    m.T = pyo.RangeSet(0, T - 1)

    m.E_max = pyo.Var(
        domain=pyo.NonNegativeReals, bounds=(0, config.get("max_batt_limit_kwh", 50))
    )

    m.grid_import = pyo.Var(m.T, domain=pyo.NonNegativeReals, bounds=(0, P_grid_max))
    m.grid_export = pyo.Var(m.T, domain=pyo.NonNegativeReals, bounds=(0, P_grid_max))
    m.charge = pyo.Var(m.T, domain=pyo.NonNegativeReals, bounds=(0, P_ch_max))
    m.discharge = pyo.Var(m.T, domain=pyo.NonNegativeReals, bounds=(0, P_dis_max))
    m.soc = pyo.Var(m.T, domain=pyo.NonNegativeReals)
    m.soc_end = pyo.Var(domain=pyo.NonNegativeReals)

    # Constraints
    def balance_rule(m, t):
        return (
            pv[t] + m.grid_import[t] - m.grid_export[t] + m.discharge[t]
            == load[t] + m.charge[t]
        )

    m.balance = pyo.Constraint(m.T, rule=balance_rule)

    def soc_limit_rule(m, t):
        return m.soc[t] <= m.E_max

    m.soc_limit = pyo.Constraint(m.T, rule=soc_limit_rule)

    # Zyklische Bedingung: Start-SoC = End-SoC (verhindert "Gratis-Energie" am Ende)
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
        return op_cost + inv_cost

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
    df["optimized_E_max"] = pyo.value(m.E_max)
    df["used_import_price"] = price_buy
    df["used_export_price"] = price_sell

    return df
