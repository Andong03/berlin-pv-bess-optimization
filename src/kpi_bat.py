import pandas as pd
import numpy as np


def compute_kpi_scenarios_battery(
    results_dict: dict[str, pd.DataFrame], config: dict
) -> pd.DataFrame:
    """
    Wrapper: Nimmt das Dictionary mit den 3 Technical Cases (Fixed, Spot, Zero),
    berechnet für jedes die KPIs und gibt eine Vergleichstabelle zurück.
    """
    summary_list = []

    # Iteration über 'fixed', 'spot', 'zero'
    for scenario_name, df_result in results_dict.items():
        # Wir übergeben den Namen, damit er im Ergebnis steht
        kpi = compute_kpi_battery(df_result, config, label=scenario_name)
        summary_list.append(kpi)

    # Umwandlung in ein schönes DataFrame für Plots/Excel
    df_summary = pd.DataFrame(summary_list)

    # Setzt den Technical Case als Index (sieht besser aus bei der Ausgabe)
    if "Technical Case" in df_summary.columns:
        df_summary.set_index("Technical Case", inplace=True)

    return df_summary


def compute_kpi_battery(df_all: pd.DataFrame, config: dict, label: str = None) -> dict:
    """
    PV + Battery KPIs.
    Berechnet physikalische und finanzielle Kennzahlen basierend auf der Simulation.

    WICHTIG: Nutzt 'used_export_price' für korrekte Umsätze in allen Szenarien.
    """
    df = df_all.copy()

    # 1. Physikalische Summen
    total_gen = df["generation"].sum()
    total_demand = df["demand"].sum()
    grid_import = df["grid_import"].sum()
    grid_export = df["grid_export"].sum()

    # Self-Consumption (Was nicht exportiert wurde, wurde selbst verbraucht)
    # Logik: Erzeugung - Export = Eigenverbrauch (Batterieverluste zählen hier oft rein)
    # Präziser wäre: generation - export.
    # (Achtung: grid_export kann theoretisch durch Batterie-Entladung höher als PV sein,
    # aber wir nehmen hier den PV-Fokus).
    pv_self_consumed = max(total_gen - grid_export, 0.0)
    scr = (pv_self_consumed / total_gen) if total_gen > 0 else 0.0
    ssi = (1.0 - (grid_import / total_demand)) if total_demand > 0 else 0.0

    # 2. Battery Metrics
    # Throughput als Summe (Rein + Raus)
    throughput = (df["batt_charge"] + df["batt_discharge"]).sum()

    # --- ÄNDERUNG 1: Dynamische Kapazität auslesen ---
    if "optimized_E_max" in df.columns:
        E_max = float(df["optimized_E_max"].iloc[0])
    else:
        E_max = float(config.get("batt_E_max_kwh", 0.0))

    # Zyklen: (Gesamtumsatz / 2) / Kapazität -> Ein Vollzyklus = 1x laden + 1x entladen
    eq_cycles = (throughput / (2 * E_max)) if E_max > 0 else 0.0
    soc_pct = (df["soc"] / E_max) * 100.0 if E_max > 0 else df["soc"] * 0.0

    # 3. Capture Rates (Qualität der Vermarktung)
    # A) Reference Capture Rate (Wie gut passt PV zur Börse? - Ohne Batterie-Einfluss)
    spot = df["spotprice"]
    market_value_pv = (df["generation"] * spot).sum()
    ref_capture_price = (market_value_pv / total_gen) if total_gen > 0 else 0.0
    avg_spot_price = spot.mean()

    # B) System Capture Price (Was haben wir TATSÄCHLICH für den Export bekommen?)
    # Hier nutzen wir die neue Spalte "used_export_price"
    if "used_export_price" in df.columns:
        realized_revenue = (df["grid_export"] * df["used_export_price"]).sum()
    else:
        # Fallback, falls Spalte fehlt (sollte nicht passieren)
        print("Warning: 'used_export_price' missing. Using fixed config price.")
        p_fix = float(config.get("feed_in_price_eur_per_kwh", 0.0))
        realized_revenue = grid_export * p_fix

    system_capture_price = (realized_revenue / grid_export) if grid_export > 0 else 0.0

    # 4. Financials (NPV & LCOE)
    # --- ÄNDERUNG 2: Batterie-Investitionskosten zum CAPEX addieren ---
    base_capex = float(config.get("capex_eur", 0.0))
    batt_capex = E_max * float(config.get("batt_capex_per_kwh", 500.0))
    capex = base_capex + batt_capex

    years = int(config["years"])
    r = float(config["discount_rate"])
    degradation = float(config["degradation"])
    opex = capex * float(config["opex_rate"])
    p_buy = float(config.get("power_price_eur_per_kwh", 0.40))
    e_esc = float(config["price_escalation"])

    # Cashflow Berechnung für Jahr 1 (Basis)
    # Ersparnis = Kosten ohne PV - Kosten mit PV
    cost_no_pv = total_demand * p_buy
    cost_with_pv = grid_import * p_buy
    savings_y1 = cost_no_pv - cost_with_pv

    revenue_y1 = realized_revenue  # Aus Schritt 3B

    # Dynamische NPV-Schleife (ersetzt die alte statische Funktion)
    npv_sum = -capex
    npv_energy = 0.0  # Für LCOE

    for t in range(1, years + 1):
        # Faktoren für dieses Jahr
        disc_factor = (1 + r) ** t
        deg_factor = (1 - degradation) ** (t - 1)
        price_factor = (1 + e_esc) ** (t - 1)

        # Cashflow Komponenten skalieren
        # Annahme: Mengen degradieren, Strompreise steigen
        curr_savings = savings_y1 * deg_factor * price_factor
        curr_revenue = (
            revenue_y1 * deg_factor * price_factor
        )  # Auch Spotpreise steigen mit Inflation
        curr_opex = opex * ((1 + 0.02) ** (t - 1))  # Annahme 2% Inflation auf Opex

        cashflow = curr_savings + curr_revenue - curr_opex
        npv_sum += cashflow / disc_factor

        # Energie für LCOE (diskontiert)
        npv_energy += (total_gen * deg_factor) / disc_factor

    # KPIs finalisieren
    lcoe = (abs(npv_sum - (-capex) + capex) / npv_energy) if npv_energy > 0 else 999.0
    # ^ Vereinfachtes LCOE (Kosten / Energie), oft wird reiner Kosten-Barwert genommen:
    lcoe_simple = (
        capex + sum(opex / (1 + r) ** t for t in range(1, years + 1))
    ) / npv_energy

    roi = ((npv_sum + capex) / capex) * 100.0 if capex > 0 else 0.0

    # Return Dictionary
    return {
        "Technical Case": label if label else config.get("scenario", "Unknown"),
        # --- ÄNDERUNG 3: Gewählte Batteriegröße im Output anzeigen ---
        "Opt. Battery (kWh)": round(E_max, 2),
        # Physical
        "Gen (MWh)": round(total_gen / 1000, 2),
        "Load (MWh)": round(total_demand / 1000, 2),
        "Import (MWh)": round(grid_import / 1000, 2),
        "Export (MWh)": round(grid_export / 1000, 2),
        # Quality
        "Self-Cons. (%)": round(scr * 100, 1),
        "Autarky (%)": round(ssi * 100, 1),
        "Cycles": round(eq_cycles, 1),
        # Financial
        "Revenue (EUR)": round(realized_revenue, 0),
        "Savings (EUR)": round(savings_y1, 0),
        "NPV (EUR)": round(npv_sum, 0),
        "ROI (%)": round(roi, 1),
        "Export Price (ct/kWh)": round(system_capture_price * 100, 2),
    }
