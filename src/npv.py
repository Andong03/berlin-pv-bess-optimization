import numpy as np


def calculate_npv(df, config):
    # --- DEBUGGING START ---
    print(f"\n--- DEBUG CHECK: {config.get('scenario_name', 'Unnamed')} ---")

    # --- A. Parameter laden ---
    capex = config["capex_eur"]
    years = config["years"]
    r = config["discount_rate"]
    d = config["degradation"]
    e = config["price_escalation"]

    opex_annual = capex * config["opex_rate"]
    p_retail_base = config["power_price_eur_per_kwh"]

    # Check 1: Wurde der EEG Preis richtig geladen?
    eeg_price_check = config.get("eeg_fit_eur_per_kwh", "MISSING")
    print(f"-> Config EEG Preis: {eeg_price_check} EUR/kWh")

    # --- B. Basis-Volumen aus Jahr 1 ---
    vol_self_base = df["self_consumption_kw"].sum()
    total_gen = df["generation"].sum()
    vol_export_base = total_gen - vol_self_base

    # Check 2: Wird überhaupt etwas exportiert?
    print(f"-> Total Generation: {total_gen:.2f} kWh")
    print(f"-> Total Self-Cons:  {vol_self_base:.2f} kWh")
    print(f"-> Total Export:     {vol_export_base:.2f} kWh")

    if vol_export_base <= 0.001:
        print(
            "!!! ACHTUNG: Export ist 0. Daher sind alle Einnahmen 0 und alle NPVs gleich!"
        )

    # --- C. Basis-Preise für die Vergütung ---

    # 1. Fixed
    p_remun_fixed = config["eeg_fit_eur_per_kwh"]

    # 2. Variable
    if vol_export_base > 0:
        export_profile = df["generation"] - df["self_consumption_kw"]
        export_profile = np.maximum(0, export_profile)

        # Check 3: Sind die Spotpreise plausibel?
        avg_spot = df["spotprice"].mean()
        print(f"-> Durchschnittlicher Spotpreis im DF: {avg_spot:.4f}")

        revenue_variable_hourly = np.maximum(0, df["spotprice"]) * export_profile
        p_remun_variable_base = revenue_variable_hourly.sum() / vol_export_base
        print(
            f"-> Berechneter Capture Price (Base): {p_remun_variable_base:.4f} EUR/kWh"
        )
    else:
        p_remun_variable_base = 0.0

    p_remun_nocomp = 0.0

    # --- D. NPV-Container ---
    npv_results = {"npv_fixed": -capex, "npv_variable": -capex, "npv_nocomp": -capex}

    # --- E. Schleife ---
    for t in range(1, years + 1):
        deg_factor = (1 - d) ** (t - 1)
        current_self_vol = vol_self_base * deg_factor
        current_export_vol = vol_export_base * deg_factor

        current_retail_price = p_retail_base * ((1 + e) ** (t - 1))

        # Savings
        savings = current_self_vol * current_retail_price

        # Revenues
        rev_fixed = current_export_vol * p_remun_fixed

        current_p_var = p_remun_variable_base * ((1 + e) ** (t - 1))
        rev_variable = current_export_vol * current_p_var

        rev_nocomp = 0.0

        # Check 4: Was passiert im ersten Jahr?
        if t == 1:
            print(f"-> Jahr 1 Cashflow Check:")
            print(f"   Savings: {savings:.2f} EUR")
            print(f"   Revenue Fixed: {rev_fixed:.2f} EUR")
            print(f"   Revenue Var:   {rev_variable:.2f} EUR")

            if rev_fixed == 0 and rev_variable == 0:
                print("!!! BEIDE REVENUES SIND 0. Fehlerursache gefunden.")

        # Cashflows
        cf_fixed = savings + rev_fixed - opex_annual
        cf_variable = savings + rev_variable - opex_annual
        cf_nocomp = savings + rev_nocomp - opex_annual

        disc_factor = (1 + r) ** t
        npv_results["npv_fixed"] += cf_fixed / disc_factor
        npv_results["npv_variable"] += cf_variable / disc_factor
        npv_results["npv_nocomp"] += cf_nocomp / disc_factor

    print(npv_results["npv_fixed"])
    print(npv_results["npv_variable"])
    print(npv_results["npv_nocomp"])
    return npv_results
