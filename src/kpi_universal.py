import pandas as pd
import numpy as np


def compute_kpi_and_npv(
    df: pd.DataFrame, config: dict, export_price_vector: np.ndarray, label: str
) -> dict:
    """
    Die einzige, universelle Funktion zur Berechnung aller KPIs und des NPVs.
    Funktioniert für H, H-PV und H-PV-B gleichermaßen.
    """
    # 1. Physikalische Summen
    total_gen = df["generation"].sum() if "generation" in df.columns else 0.0
    total_demand = df["demand"].sum()
    grid_import = df["grid_import"].sum()
    grid_export = df["grid_export"].sum()

    # Eigenverbrauch (Erzeugung minus das, was ins Netz geht)
    pv_self_consumed = max(total_gen - grid_export, 0.0)
    scr = (pv_self_consumed / total_gen) if total_gen > 0 else 0.0
    ssi = (1.0 - (grid_import / total_demand)) if total_demand > 0 else 0.0

    # 2. Batterie-Metriken (Fallback auf 0, wenn keine Batterie da ist)
    if "optimized_E_max" in df.columns:
        e_max = float(df["optimized_E_max"].iloc[0])
        throughput = (df.get("batt_charge", 0) + df.get("batt_discharge", 0)).sum()
        eq_cycles = (throughput / (2 * e_max)) if e_max > 0 else 0.0
    else:
        e_max = 0.0
        eq_cycles = 0.0

    # 3. Erlöse berechnen (Stundenscharfe Multiplikation mit dem übergebenen Preis-Vektor für NPV)
    realized_revenue = (df["grid_export"] * export_price_vector).sum()
    system_capture_price = (realized_revenue / grid_export) if grid_export > 0 else 0.0

    # 3.1 THEORETISCHER MARKET VALUE FACTOR (Immer auf Basis des Spotpreises!)
    if "spotprice" in df.columns and grid_export > 0:
        # Durchschnittlicher Börsenpreis des gesamten Jahres
        mean_spotprice = df["spotprice"].mean()

        # Theoretischer Erlös, WENN alles zum Spotpreis verkauft worden wäre
        theoretical_spot_revenue = (df["grid_export"] * df["spotprice"]).sum()
        theoretical_capture_price = theoretical_spot_revenue / grid_export

        # Market Value Factor = Capture Price / Durchschnittspreis
        market_value_factor = (
            (theoretical_capture_price / mean_spotprice) * 100.0
            if mean_spotprice > 0
            else 0.0
        )
    else:
        market_value_factor = 0.0

    # 4. CAPEX (Investitionskosten)
    pv_capex = (
        float(config.get("capex_eur", 0.0)) if config.get("pv_enabled", False) else 0.0
    )
    batt_capex = e_max * float(config.get("batt_capex_per_kwh", 500.0))
    total_capex = pv_capex + batt_capex

    # 5. NPV Parameter
    project_lifetime_years = int(config.get("project_lifetime_years", 20))
    r = float(config.get("discount_rate", 0.0327))
    degradation = float(config.get("degradation", 0.005)) if pv_capex > 0 else 0.0
    opex = total_capex * float(config.get("opex_rate", 0.01))

    p_buy = float(config.get("power_price_eur_per_kwh", 0.396))
    e_esc = float(config.get("price_escalation", 0.02))

    # Ersparnisse im 1. Jahr (Kosten ohne Anlage minus Kosten mit Anlage)
    cost_no_pv = total_demand * p_buy
    cost_current = grid_import * p_buy
    savings_y1 = cost_no_pv - cost_current

    # 6. NPV Schleife
    npv_sum = -total_capex
    for t in range(1, project_lifetime_years + 1):
        disc_factor = (1 + r) ** t
        deg_factor = (1 - degradation) ** (t - 1)
        price_factor = (1 + e_esc) ** (t - 1)

        curr_savings = savings_y1 * deg_factor * price_factor
        curr_revenue = realized_revenue * deg_factor * price_factor
        curr_opex = opex * (1.02 ** (t - 1))  # Annahme: 2% Opex-Inflation

        cashflow = curr_savings + curr_revenue - curr_opex
        npv_sum += cashflow / disc_factor

    roi = ((npv_sum + total_capex) / total_capex) * 100.0 if total_capex > 0 else 0.0

    # 7. Standardisiertes Ausgabe-Dictionary für die Tabellen
    return {
        "Technical Case": label,
        "Opt. Battery (kWh)": round(e_max, 2),
        "Gen (MWh)": round(total_gen / 1000, 2),
        "Import (MWh)": round(grid_import / 1000, 2),
        "Export (MWh)": round(grid_export / 1000, 2),
        "Self-Cons. (%)": round(scr * 100, 1),
        "Autarky (%)": round(ssi * 100, 1),
        "Cycles": round(eq_cycles, 1),
        "Total Capex (EUR)": round(total_capex, 0),
        "NPV (EUR)": round(npv_sum, 0),
        "ROI (%)": round(roi, 1),
        "Export Price (ct/kWh)": round(system_capture_price * 100, 2),
        "Market Value Factor (%)": round(market_value_factor, 1),  # <--- NEU
        "Savings (EUR)": round(savings_y1, 0),
        "Revenue (EUR)": round(realized_revenue, 0),
    }
