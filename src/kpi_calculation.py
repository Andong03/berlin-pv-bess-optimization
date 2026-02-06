import pandas as pd
import numpy as np

from npv import calculate_npv


# Hilfsfunktion mus den ROI zu berechnen
def get_roi(npv_value, investment):
    if investment > 0:
        return (npv_value / investment) * 100
    return 0.0


def compute_kpi(df_all: pd.DataFrame, config: dict) -> dict:
    """
    Berechnet technische und ökonomische KPIs basierend auf der Config.

    Erwartet df_all mit:
    - 'generation' (PV Erzeugung in kWh)
    - 'demand' (Verbruach in kWh)
    - 'spotprice' (Börsenpreis in EUR/kWh)
    """
    # Wir arbeiten auf einer Kopie, um das Original nicht zu verändern
    df = df_all.copy()

    # self_consumption: Was zeitgleich erzeugt und verbraucht wird
    df["self_consumption_kw"] = np.minimum(df["generation"], df["demand"])

    # Summen bilden (kWh, da Daten stündlich sind)
    total_gen = df["generation"].sum()
    total_demand = df["demand"].sum()
    total_self_cons = df["self_consumption_kw"].sum()

    # 3. Technische KPIs
    # Self-consumption Rate (Eigenverbrauchsquote)
    scr = (total_self_cons / total_gen) if total_gen > 0 else 0

    # Self-sufficiency Index (Autarkiegrad)
    ssi = (total_self_cons / total_demand) if total_demand > 0 else 0

    # 4. Ökonomische KPI: Capture Rate
    # Capture Rate = (Marktwert PV / Erzeugung PV) / (Mittlerer Marktwert / Zeit)

    spot_price_kwh = df["spotprice"]

    # Marktwert der PV-Erzeugung (Revenue, wenn man alles zum Spotpreis verkaufen würde)
    market_revenue = (df["generation"] * spot_price_kwh).sum()

    # Durchschnittlicher Capture Price (EUR/kWh)
    capture_price = (market_revenue / total_gen) if total_gen > 0 else 0

    # Durchschnittlicher Marktpreis (Base Price) über den Zeitraum (EUR/kWh)
    average_market_price = spot_price_kwh.mean()

    # Capture Rate (Verhältnis)
    capture_rate = (
        (capture_price / average_market_price) if average_market_price > 0 else 0
    )

    # 5. Ökonomische KPI: LCOE (Levelized Cost of Electricity)
    # Formel: (Invest + Barwert(OPEX)) / Barwert(Generation)

    capex = config["capex_eur"]
    years = config["years"]
    discount_rate = config["discount_rate"]
    degradation = config["degradation"]

    # Jährliche Betriebskosten (OPEX) als Anteil vom CAPEX
    opex_annual = capex * config["opex_rate"]

    # Wir nehmen an, dass das simulierte Jahr repräsentativ für alle Jahre ist.
    # Rentenbarwertfaktor (Annuity Factor) für gleichbleibende Zahlungen/Erträge
    if discount_rate > 0:
        annuity_factor = (1 - (1 + discount_rate) ** -years) / discount_rate
    else:
        annuity_factor = years

    # Gesamtkosten (Barwert) = CAPEX + (OPEX_pro_Jahr * Rentenbarwertfaktor)
    npv_costs = capex + (opex_annual * annuity_factor)

    # Berechnung des diskontierten Energieertrags unter Berücksichtigung der Degradation
    npv_energy = 0
    for t in range(1, years + 1):
        # Ertrag im Jahr t (Jahr 1 hat t=1, also keine Degradation im ersten Jahr)
        yearly_yield = total_gen * ((1 - degradation) ** (t - 1))
        # Diskontierung des Ertrags
        npv_energy += yearly_yield / ((1 + discount_rate) ** t)

    lcoe = (npv_costs / npv_energy) if npv_energy > 0 else 0

    npv = calculate_npv(df, config)

    # 6. Ergebnis Dictionary packen
    return {
        "Scenario": config.get("scenario_name", "Unknown"),
        # Tech
        "Generation (kWh)": round(total_gen, 1),
        "Demand (kWh)": round(total_demand, 1),
        "Self-Consumption Rate": round(scr, 4),  # z.B. 0.3521
        "Self-Sufficiency Index": round(ssi, 4),  # z.B. 0.2840
        # Econ
        "Capture Rate": round(capture_rate, 4),  # z.B. 0.8900
        "LCOE (EUR/kWh)": round(lcoe, 4),  # z.B. 0.0950
        # --- Financial Results (NPV Matrix) ---
        "NPV Fixed (EUR)": round(npv["npv_fixed"], 4),  # EEG / FiT
        "NPV Variable (EUR)": round(
            npv["npv_variable"], 4
        ),  # Spotmarkt (mit Eskalation)
        "NPV No Comp (EUR)": round(npv["npv_nocomp"], 4),  # Keine Vergütung
        # --- Financials (Relative ROI in %) ---
        "ROI Fixed (%)": round(get_roi(npv["npv_fixed"], capex), 1),
        "ROI Variable (%)": round(get_roi(npv["npv_variable"], capex), 1),
        "ROI No Comp (%)": round(get_roi(npv["npv_nocomp"], capex), 1),
        # Zusatzinfos (Debugging)
        "Avg Market Price (EUR/kWh)": round(average_market_price, 4),
        "Avg PV Capture Price (EUR/kWh)": round(capture_price, 4),
    }
