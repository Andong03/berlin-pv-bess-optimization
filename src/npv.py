import numpy as np


def calculate_npv(df, config):
    # --- A. Parameter laden ---
    capex = config["capex_eur"]
    years = config["years"]
    r = config["discount_rate"]
    d = config["degradation"]
    e = config["price_escalation"]

    opex_annual = capex * config["opex_rate"]
    p_retail_base = config["power_price_eur_per_kwh"]
    p_remun_fixed = config["feed_in_price_eur_per_kwh"]

    # --- B. Basis-Volumen aus Jahr 1 ---
    vol_self_base = df["self_consumption_kw"].sum()
    total_gen = df["generation"].sum()
    vol_export_base = total_gen - vol_self_base

    # --- C. Basis-Preise für die Vergütung ---
    # 1. Fixed (Bereits geladen)

    # 2. Variable (Capture Price Berechnung)
    if vol_export_base > 0:
        export_profile = np.maximum(0, df["generation"] - df["self_consumption_kw"])
        # Berechnung des gewichteten Marktwerts (Capture Price)
        revenue_variable_hourly = np.maximum(0, df["spotprice"]) * export_profile
        p_remun_variable_base = revenue_variable_hourly.sum() / vol_export_base
    else:
        p_remun_variable_base = 0.0

    # --- D. NPV-Container initialisieren ---
    npv_results = {"npv_fixed": -capex, "npv_variable": -capex, "npv_nocomp": -capex}

    # --- E. Jährliche Cashflow-Schleife ---
    for t in range(1, years + 1):
        # Berücksichtigung von Degradation und Preissteigerung
        deg_factor = (1 - d) ** (t - 1)
        current_self_vol = vol_self_base * deg_factor
        current_export_vol = vol_export_base * deg_factor

        current_retail_price = p_retail_base * ((1 + e) ** (t - 1))
        current_p_var = p_remun_variable_base * ((1 + e) ** (t - 1))

        # Einsparungen durch Eigenverbrauch
        savings = current_self_vol * current_retail_price

        # Einnahmen aus Einspeisung für die drei Szenarien
        rev_fixed = current_export_vol * p_remun_fixed
        rev_variable = current_export_vol * current_p_var
        rev_nocomp = 0.0

        # Jährliche Cashflows (Einsparungen + Einspeisung - Betriebskosten)
        cf_fixed = savings + rev_fixed - opex_annual
        cf_variable = savings + rev_variable - opex_annual
        cf_nocomp = savings + rev_nocomp - opex_annual

        # Abzinsung (Discounting)
        disc_factor = (1 + r) ** t
        npv_results["npv_fixed"] += cf_fixed / disc_factor
        npv_results["npv_variable"] += cf_variable / disc_factor
        npv_results["npv_nocomp"] += cf_nocomp / disc_factor

    return npv_results


# src/npv.py
import numpy as np


def calculate_npv_battery_fixed(df, config):
    capex = float(config["capex_eur"])
    years = int(config["years"])
    r = float(config["discount_rate"])
    d = float(config["degradation"])
    e = float(config["price_escalation"])

    opex_annual = capex * float(config["opex_rate"])
    p_retail0 = float(config["power_price_eur_per_kwh"])
    p_fit = float(config["feed_in_price_eur_per_kwh"])

    demand_base = float(df["demand"].sum())
    imp_base = float(df["grid_import"].sum())
    exp_base = float(df["grid_export"].sum())

    npv = -capex
    for t in range(1, years + 1):
        deg = (1.0 - d) ** (t - 1)
        p_retail = p_retail0 * ((1.0 + e) ** (t - 1))

        demand = demand_base * deg
        imp = imp_base * deg
        exp = exp_base * deg

        baseline_cost = demand * p_retail
        system_cost = imp * p_retail - exp * p_fit + opex_annual

        cf = baseline_cost - system_cost
        npv += cf / ((1.0 + r) ** t)

    return {"npv_fixed": npv}
