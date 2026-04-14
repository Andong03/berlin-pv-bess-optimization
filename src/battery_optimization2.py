from __future__ import annotations

import numpy as np
import pandas as pd
import pyomo.environ as pyo


def run_optimization_scenarios2(
    df_all: pd.DataFrame, config: dict
) -> dict[str, pd.DataFrame]:
    results = {}
    T = len(df_all)

    # 1. Preisvektoren (wie gehabt)
    fixed_val = float(config.get("feed_in_price_eur_per_kwh", 0.0))
    vec_fixed = np.full(T, fixed_val, dtype=float)
    vec_spot = df_all["spotprice"].to_numpy(dtype=float)
    vec_zero = np.full(T, 0.0, dtype=float)

    scenarios = {"fixed": vec_fixed, "spot": vec_spot, "zero": vec_zero}

    for name, price_vec in scenarios.items():
        # Aufruf der Optimierung mit Kapazitäts-Variable
        df_res = optimize_battery_dispatch2(
            df_all, config, export_price_vector=price_vec
        )
        df_res["scenario"] = name
        results[name] = df_res

    return results


def optimize_battery_dispatch2(
    df_all: pd.DataFrame,
    config: dict,
    export_price_vector: np.ndarray | None = None,
) -> pd.DataFrame:
    df = df_all.copy()
    T = len(df)

    # --- Parameter aus Config ---
    eta_ch = float(config["batt_eta_ch"])
    eta_dis = float(config["batt_eta_dis"])
    P_ch_max = float(config["batt_P_ch_max_kw"])
    P_dis_max = float(config["batt_P_dis_max_kw"])
    P_grid_max = float(config.get("grid_power_limit_kw", 30.0))

    # NPV / Kosten Parameter
    capex_per_kwh = float(config.get("batt_cape_per_kwh", 500.0))
    lifetime = float(config.get("batt_lifetime_years", 10.0))
    # Kostenanteil für den aktuellen Zeitraum (T Stunden)
    cost_per_kwh_sim = (capex_per_kwh / lifetime) * (T / 8760)

    # Preise
    price_buy = np.full(
        T, float(config.get("power_price_eur_per_kwh", 0.30)), dtype=float
    )
    price_sell = export_price_vector if export_price_vector is not None else np.zeros(T)

    # Zeitreihen
    load = df["demand"].to_numpy(dtype=float)
    pv = df["generation"].to_numpy(dtype=float)

    # --- Pyomo Modell (Struktur wie vorher) ---
    m = pyo.ConcreteModel()
    m.T = pyo.RangeSet(0, T - 1)

    # NEU: E_max ist jetzt eine Variable (begrenzt z.B. auf max 50 kWh)
    m.E_max = pyo.Var(domain=pyo.NonNegativeReals, bounds=(0, 50))

    # Variablen (wie vorher)
    m.grid_import = pyo.Var(m.T, domain=pyo.NonNegativeReals, bounds=(0, P_grid_max))
    m.grid_export = pyo.Var(m.T, domain=pyo.NonNegativeReals, bounds=(0, P_grid_max))
    m.charge = pyo.Var(m.T, domain=pyo.NonNegativeReals, bounds=(0, P_ch_max))
    m.discharge = pyo.Var(m.T, domain=pyo.NonNegativeReals, bounds=(0, P_dis_max))
    m.soc = pyo.Var(m.T, domain=pyo.NonNegativeReals)  # Obere Grenze per Constraint
    m.soc_end = pyo.Var(domain=pyo.NonNegativeReals)

    # --- Constraints (Minimale Änderungen für E_max Kopplung) ---

    # PV + Netz + Entladung = Last + Ladung
    def balance_rule(m, t):
        return (
            pv[t] + m.grid_import[t] - m.grid_export[t] + m.discharge[t]
            == load[t] + m.charge[t]
        )

    m.balance = pyo.Constraint(m.T, rule=balance_rule)

    # Dynamische SoC Grenze
    def soc_limit_rule(m, t):
        return m.soc[t] <= m.E_max

    m.soc_limit = pyo.Constraint(m.T, rule=soc_limit_rule)

    # SoC Dynamik (identisch zu vorher)
    # Startet hier beispielhaft bei 0, kann auf m.E_max * 0.5 gesetzt werden
    m.soc_init = pyo.Constraint(expr=m.soc[0] == 0)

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

    # --- Zielfunktion (Erweitert um Investitionskosten) ---
    def obj_rule(m):
        # Betriebskosten (Import - Export)
        op_cost = sum(
            m.grid_import[t] * price_buy[t] - m.grid_export[t] * price_sell[t]
            for t in m.T
        )
        # Investitionskosten für die gewählte Größe
        inv_cost = m.E_max * cost_per_kwh_sim
        return op_cost + inv_cost

    m.obj = pyo.Objective(rule=obj_rule, sense=pyo.minimize)

    # --- Solve & Extraction (wie vorher) ---
    solver = pyo.SolverFactory(config.get("lp_solver", "highs"))
    solver.solve(m)

    df["grid_import"] = np.array([pyo.value(m.grid_import[t]) for t in range(T)])
    df["grid_export"] = np.array([pyo.value(m.grid_export[t]) for t in range(T)])
    df["batt_charge"] = np.array([pyo.value(m.charge[t]) for t in range(T)])
    df["batt_discharge"] = np.array([pyo.value(m.discharge[t]) for t in range(T)])
    df["soc"] = np.array([pyo.value(m.soc[t]) for t in range(T)])
    df["used_export_price"] = price_sell
    # Die optimierte Kapazität als Info mitspeichern
    df["optimized_E_max"] = pyo.value(m.E_max)

    print(f"Optimierte Batteriegröße (E_max): {pyo.value(m.E_max):.2f} kWh")
    return df
