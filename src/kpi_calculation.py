import pandas as pd
import numpy as np


def compute_kpi(df_all: pd.DataFrame, config: dict) -> dict:
    """
    Berechnet technische und ökonomische KPIs basierend auf der Config.

    Erwartet df_all mit:
    - 'generation' (PV Erzeugung)
    - 'demand' (Last)
    - 'spotprice' (Börsenpreis in EUR/MWh oder EUR/kWh -> wird geprüft)
    """
    # 1. Datenbasis vorbereiten
    # Wir arbeiten auf einer Kopie, um das Original nicht zu verändern
    df = df_all.copy()

    # 2. Energieflüsse berechnen (stündlich)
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
    # Wir müssen prüfen, ob 'spotprice' in EUR/MWh oder EUR/kWh ist.
    # Üblich bei Spotdaten ist EUR/MWh. Deine Config hat EUR/kWh für Fixpreise,
    # aber der Dataframe kommt aus 'strompreise26stunden.csv'.
    # Annahme: Dataframe Spotpreis ist EUR/MWh (Standard).

    spot_price_col = "spotprice"  # oder wie du es im vorherigen Schritt benannt hast

    # Wir rechnen alles temporär in EUR/kWh um für die Berechnung
    spot_price_kwh = df[spot_price_col]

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

    # Gesamterzeugung (diskontiert) = Jahresertrag * Rentenbarwertfaktor
    # (Man diskontiert auch die kWh, um den Zeitwert widerzuspiegeln)
    npv_energy = total_gen * annuity_factor

    lcoe = (npv_costs / npv_energy) if npv_energy > 0 else 0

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
        # Zusatzinfos (Debugging)
        "Avg Market Price (EUR/kWh)": round(average_market_price, 4),
        "Avg PV Capture Price (EUR/kWh)": round(capture_price, 4),
    }
