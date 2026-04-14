import pandas as pd
import numpy as np

from npv import calculate_npv


# RECHNUNG: Hilfsfunktion, um den ROI zu berechnen (NPV geteilt durch Investment)
def get_roi(npv_value, investment):
    if investment > 0:
        return (npv_value / investment) * 100
    return 0.0


def compute_kpi(df_all: pd.DataFrame, config: dict) -> dict:
    """
    Berechnet technische und ökonomische KPIs basierend auf der Config.
    Originale Rechnungen bleiben erhalten, Ausgabe ist für das Dashboard synchronisiert.
    """
    df = df_all.copy()

    # RECHNUNG: self_consumption bestimmen (Minimum aus zeitgleicher Erzeugung und Verbrauch)
    df["self_consumption_kw"] = np.minimum(df["generation"], df["demand"])

    # RECHNUNG: Stündliche Werte zu Gesamtsummen aufaddieren (in kWh)
    total_gen = df["generation"].sum()
    total_demand = df["demand"].sum()
    total_self_cons = df["self_consumption_kw"].sum()

    # RECHNUNG: Import ist der Gesamtbedarf abzüglich dessen, was wir selbst decken
    grid_import = total_demand - total_self_cons
    # RECHNUNG: Export ist die Gesamterzeugung abzüglich dessen, was wir selbst verbrauchen
    grid_export = total_gen - total_self_cons

    # 3. Technische KPIs
    # RECHNUNG: Self-consumption Rate (Eigenverbrauchsquote)
    scr = (total_self_cons / total_gen) if total_gen > 0 else 0

    # RECHNUNG: Self-sufficiency Index (Autarkiegrad)
    ssi = (total_self_cons / total_demand) if total_demand > 0 else 0

    # 4. Ökonomische KPI: Capture Rate
    spot_price_kwh = df["spotprice"]

    # RECHNUNG: Marktwert der PV-Erzeugung (Erzeugung * Börsenpreis)
    market_revenue = (df["generation"] * spot_price_kwh).sum()

    # RECHNUNG: Durchschnittlicher Capture Price (EUR/kWh)
    capture_price = (market_revenue / total_gen) if total_gen > 0 else 0

    # RECHNUNG: Durchschnittlicher Marktpreis (Base Price) über den Zeitraum
    average_market_price = spot_price_kwh.mean()

    # RECHNUNG: Capture Rate (Verhältnis Capture Price zu Marktpreis)
    capture_rate = (
        (capture_price / average_market_price) if average_market_price > 0 else 0
    )

    # 5. Ökonomische KPI: LCOE (Levelized Cost of Electricity)
    capex = config["capex_eur"] if config.get("pv_enabled", False) else 0.0
    years = config["years"]
    discount_rate = config["discount_rate"]
    degradation = config["degradation"]

    # RECHNUNG: Jährliche Betriebskosten (OPEX) als Anteil vom CAPEX
    opex_annual = capex * config["opex_rate"]

    # RECHNUNG: Rentenbarwertfaktor (Annuity Factor) berechnen
    if discount_rate > 0:
        annuity_factor = (1 - (1 + discount_rate) ** -years) / discount_rate
    else:
        annuity_factor = years

    # RECHNUNG: Gesamtkosten im Barwert (CAPEX + abgezinste OPEX)
    npv_costs = capex + (opex_annual * annuity_factor)

    # RECHNUNG: Diskontierter Energieertrag unter Berücksichtigung der jährlichen Degradation
    npv_energy = 0
    for t in range(1, years + 1):
        yearly_yield = total_gen * ((1 - degradation) ** (t - 1))
        npv_energy += yearly_yield / ((1 + discount_rate) ** t)

    # RECHNUNG: LCOE Formel (Kosten / Energie)
    lcoe = (npv_costs / npv_energy) if npv_energy > 0 else 0

    # RECHNUNG: NPV über die externe Funktion aufrufen (liefert Dict zurück)
    npv = calculate_npv(df, config)

    # --- Vorbereitung für die standardisierte Tabellenausgabe ---
    # Wir nehmen den Fixed-NPV als Standard für H-PV, passend zum "Fixed" Vergleichsszenario
    npv_val = npv.get("npv_fixed", 0.0)

    # RECHNUNG: ROI basierend auf dem ermittelten NPV
    roi_val = get_roi(npv_val, capex)

    # RECHNUNG: Ersparnis im Jahr 1 (Eigengenutzter Strom * Strombezugspreis)
    p_buy = float(config.get("power_price_eur_per_kwh", 0.396))
    savings_y1 = total_self_cons * p_buy

    # RECHNUNG: Direkter Erlös im Jahr 1 (Exportierter Strom * feste EEG-Vergütung)
    p_fix = float(config.get("feed_in_price_eur_per_kwh", 0.0778))
    revenue_y1 = grid_export * p_fix

    # 6. Ergebnis Dictionary packen (Synchronisiert mit den Batterie-Schlüsseln)
    return {
        "Technical Case": config.get("scenario_name", "Unknown"),
        # --- Neue Keys für lückenloses pd.concat ---
        "Opt. Battery (kWh)": 0.0,
        "Gen (MWh)": round(total_gen / 1000, 2),
        "Import (MWh)": round(grid_import / 1000, 2),
        "Export (MWh)": round(grid_export / 1000, 2),
        "Self-Cons. (%)": round(scr * 100, 1),
        "Autarky (%)": round(ssi * 100, 1),
        "Cycles": 0.0,
        "Total Capex (EUR)": round(capex, 0),
        "NPV (EUR)": round(npv_val, 0),
        "ROI (%)": round(roi_val, 1),
        "Export Price (ct/kWh)": round(p_fix * 100, 2),
        "Savings (EUR)": round(savings_y1, 0),
        "Revenue (EUR)": round(revenue_y1, 0),
        # --- Alte Keys sicherheitshalber mitführen ---
        "Capture Rate": round(capture_rate, 4),
        "LCOE (EUR/kWh)": round(lcoe, 4),
        "NPV Fixed (EUR)": round(npv.get("npv_fixed", 0), 4),
        "NPV Variable (EUR)": round(npv.get("npv_variable", 0), 4),
        "NPV No Comp (EUR)": round(npv.get("npv_nocomp", 0), 4),
    }
