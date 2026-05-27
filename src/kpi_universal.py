import pandas as pd
import numpy as np


def run_kpi_scenarios(results_dict: dict, config: dict, price_scenarios: dict) -> list:
    """
    Analog zur Optimierung: Diese Funktion iteriert über alle Ergebnisse
    und berechnet die KPIs einheitlich auf Basis des Szenario-Dictionarys.
    """
    kpi_list = []
    for case, df_res in results_dict.items():
        # Extrahiert beide Vektoren für das aktuelle Szenario exakt aus dem Dictionary
        import_vec = price_scenarios[case]["import"]
        export_vec = price_scenarios[case]["export"]

        # Berechnet die KPIs
        kpi = compute_kpi_and_npv(
            df_res,
            config,
            import_price_vector=import_vec,
            export_price_vector=export_vec,
            label=case,
        )
        kpi_list.append(kpi)

    # --- Delta KPIs relative to fixed reference case ---
    reference = next(
        (k for k in kpi_list if k["Regulation Case"] == "A: Fixed Reference"), None
    )
    if reference is not None:
        ref_npv = reference["NPV (EUR)"]
        ref_subsidy = reference["Fiscal Burden (EUR)"]
        for kpi in kpi_list:
            kpi["Delta NPV (EUR)"] = round(kpi["NPV (EUR)"] - ref_npv, 0)
            kpi["Delta Subsidy Cost (EUR)"] = round(
                kpi["Fiscal Burden (EUR)"] - ref_subsidy, 0
            )
            kpi["Delta Welfare (EUR)"] = round(
                kpi["Welfare (EUR)"] - reference["Welfare (EUR)"], 0
            )

    return kpi_list


def compute_kpi_and_npv(
    df: pd.DataFrame,
    config: dict,
    import_price_vector: np.ndarray,
    export_price_vector: np.ndarray,
    label: str,
) -> dict:
    """
    Universelle Funktion zur Berechnung aller KPIs, des NPVs und der Systemeffekte.
    Berücksichtigt reale Cashflows und stündlich dynamische Import-/Exportpreise.
    """

    # --- 0. Preisvektoren direkt aus den übergebenen Argumenten setzen ---
    p_buy = import_price_vector
    p_sell = export_price_vector

    p_spot = df["spotprice"].to_numpy()

    # --- 1. Physikalische Summen & Energiebilanz ---
    P_gen = df["generation"].to_numpy()
    P_load = df["demand"].to_numpy()
    P_import = df["grid_import"].to_numpy()
    P_export = df["grid_export"].to_numpy()
    P_curt = df["curtailment"].to_numpy()

    # Zählt die Stunden, in denen gleichzeitig Strom importiert und exportiert wird
    simultaneous_io_hours = np.sum((P_import > 0) & (P_export > 0))

    E_gen = P_gen.sum()
    E_load = P_load.sum()
    E_import = P_import.sum()
    E_export = P_export.sum()

    # Eigenverbrauch (Self-Consumption) & Autarkie (Self-Sufficiency Index - SSI)
    E_self_consumed = max(E_gen - E_export, 0.0)
    SCR = (E_self_consumed / E_gen) if E_gen > 0 else 0.0
    SSI = (1.0 - (E_import / E_load)) if E_load > 0 else 0.0

    # Curtailment Rate (r_curt)
    E_pot = E_gen
    E_curt = df["curtailment"].to_numpy().sum()
    r_curt = (E_curt / E_pot) if E_pot > 0 else 0.0

    # --- 2. Batterie-Metriken ---
    if "optimized_E_max" in df.columns:
        E_max = float(df["optimized_E_max"].iloc[0])
        throughput = (df.get("batt_charge", 0) + df.get("batt_discharge", 0)).sum()
        eq_cycles = (throughput / (2 * E_max)) if E_max > 0 else 0.0
    else:
        E_max = 0.0
        eq_cycles = 0.0

    # --- 3. Systemeffekte (Fiscal Burden & Market Value) ---
    # Capture Price (CP), Base Price (BP) und Capture Rate (CR)

    if E_export > 0 and p_spot.any():
        CP = (P_export * p_spot).sum() / E_export
        BP = p_spot.mean()
        CR = (CP / BP) if BP > 0 else 0.0
    else:
        CP = 0.0
        BP = 0.0
        CR = 0.0

    # Jährliche Subventionskosten (S_n) durch Einspeisevergütungen über Marktwert
    S_n = ((p_sell - p_spot) * P_export).sum()

    # --- 4. CAPEX & OPEX ---
    pv_capex = float(config.get("capex_eur", 0.0))
    batt_capex = E_max * float(config.get("batt_capex_per_kwh", 500.0))
    CAPEX_total = pv_capex + batt_capex

    OPEX_annual = pv_capex * float(config.get("pv_opex_rate", 0.01))

    # --- 5. Cashflows (Real Economic Terms) ---
    # Der Basis-Preis des Haushalts ohne PV und ohne Tarifwechsel (Status Quo)
    p_base = float(config.get("power_price_eur_per_kwh", 0.37))

    # Kosten, die der Haushalt GANZ OHNE Anlage hätte (7000 kWh * 37 Cent)
    baseline_costs = (P_load * p_base).sum()

    # Tatsächliche Kosten für den restlichen Netzbezug im aktuellen Szenario
    actual_import_costs = (P_import * p_buy).sum()

    # Die echte Ersparnis = Status Quo Kosten MINUS neue Restkosten
    # (Das belohnt jetzt sowohl den Eigenverbrauch als auch den günstigeren Zukauf!)
    avoided_costs = baseline_costs - actual_import_costs

    export_revenues = (P_export * p_sell).sum()

    # Konstanter jährlicher Cashflow CF_n (Keine nominale Inflation/Degradation!)
    CF_n = avoided_costs + export_revenues - OPEX_annual

    # --- 6. NPV und S_total Berechnung (Barwertmethode) ---
    N = int(config.get("project_lifetime_years", 20))
    r = float(config.get("discount_rate", 0.025))  # Angepasst auf 2.5% Fallback
    batt_lifetime = int(config.get("batt_lifetime_years", 10.0))

    # Berechnung des Rentenbarwertfaktors (Present Value Factor) für jährliche Flüsse
    PV_factor = sum(1 / ((1 + r) ** n) for n in range(1, N + 1))

    # A. Discounted CAPEX (Initiale Kosten + Abgezinster Batterie-Austausch im Jahr 10)
    disc_batt_replace = (
        (batt_capex / ((1 + r) ** batt_lifetime)) if batt_lifetime < N else 0.0
    )
    PV_CAPEX = CAPEX_total + disc_batt_replace

    # B. Discounted OPEX (Abgezinste jährliche Betriebskosten)
    PV_OPEX = OPEX_annual * PV_factor

    # C. Discounted Revenues (Abgezinste Erlöse und Ersparnisse)
    PV_Export = export_revenues * PV_factor
    PV_Saved = avoided_costs * PV_factor

    # D. NPV (Net Present Value)
    # Die Summe dieser vier Barwerte ergibt exakt den NPV!
    NPV = -PV_CAPEX - PV_OPEX + PV_Export + PV_Saved

    # Fiscal Burden Barwert
    S_total = 0.0
    for n in range(1, N + 1):
        S_total += S_n / ((1 + r) ** n)

    ROI = (NPV / CAPEX_total) * 100.0 if CAPEX_total > 0 else 0.0

    # --- 6.5 Dynamische Amortisationszeit ---
    dynamic_payback = float("inf")
    cumulative_pv = 0.0
    previous_cumulative_pv = 0.0

    if CF_n > 0:
        for year in range(1, N + 1):
            discounted_cf = CF_n / ((1 + r) ** year)
            cumulative_pv += discounted_cf

            if cumulative_pv >= CAPEX_total:
                remaining_to_cover = CAPEX_total - previous_cumulative_pv
                fraction = remaining_to_cover / discounted_cf
                dynamic_payback = round((year - 1) + fraction, 1)
                break

            previous_cumulative_pv = cumulative_pv

    # print(simultaneous_io_hours)

    # --- 7. Standardisiertes Ausgabe-Dictionary ---
    return {
        "Regulation Case": label,
        "Opt. Battery (kWh)": round(E_max, 2),
        "Gen (MWh)": round(E_gen / 1000, 2),
        "Import (MWh)": round(E_import / 1000, 2),
        "Export (MWh)": round(E_export / 1000, 2),
        "Self-Cons. (%)": round(SCR * 100, 1),
        "Autarky (%)": round(SSI * 100, 1),
        "Cycles": round(eq_cycles, 1),
        # --- NEU: Discounted Cashflow Komponenten für das Diagramm ---
        "CAPEX (EUR)": round(PV_CAPEX, 0),
        "OPEX (EUR)": round(PV_OPEX, 0),
        "Export Revenue (EUR)": round(PV_Export, 0),
        "Saved Import (EUR)": round(PV_Saved, 0),
        "NPV (EUR)": round(NPV, 0),
        "ROI (%)": round(ROI, 1),
        "Payback (years)": (
            dynamic_payback if dynamic_payback != float("inf") else "> 20"
        ),
        "Capture Price (ct/kWh)": round(CP * 100, 2),
        "Capture Rate (%)": round(CR * 100, 1),
        "Fiscal Burden (EUR)": round(S_total, 0),
        "Curtailment (%)": round(r_curt * 100, 1),
        "Annual CF (EUR)": round(CF_n, 0),
        "Simultaneous IO (h)": int(simultaneous_io_hours),
        "Welfare (EUR)": round(NPV - S_total, 0),
    }


# def add_delta_kpis(all_results: dict) -> dict:
#     """
#     Adds Delta KPIs to each kpi_full DataFrame in all_results.
#     Deltas are computed relative to 'A: Fixed Reference' within
#     the same sensitivity run.
#     """
#     DELTA_COLUMNS = {
#         "NPV (EUR)": "Delta NPV (EUR)",
#         "Fiscal Burden (EUR)": "Delta Subsidy Cost (EUR)",
#         "Welfare (EUR)": "Delta Welfare (EUR)",
#     }

#     for sens_case, result in all_results.items():
#         df = result["kpi_full"]

#         if "A: Fixed Reference" not in df.index:
#             print(
#                 f"Warning: 'A: Fixed Reference' not found in {sens_case}, skipping deltas."
#             )
#             continue

#         ref_row = df.loc["A: Fixed Reference"]

#         for source_col, delta_col in DELTA_COLUMNS.items():
#             if source_col in df.columns:
#                 df[delta_col] = (df[source_col] - ref_row[source_col]).round(0)
#             else:
#                 print(f"Warning: '{source_col}' not found in {sens_case}, skipping.")

#         result["kpi_full"] = df

#     return all_results
