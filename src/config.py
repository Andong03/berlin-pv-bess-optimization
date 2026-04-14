# src/config.py

# --- BASE CONFIGURATION (Die "Maximale" Ausstattung) ---
BASE_CONFIG = {
    # Location
    "lat": 52.5200,
    "lon": 13.4050,
    "tz": "Europe/Berlin",
    # Demand
    "annual_kwh": 7000.0,
    "profile": "h0_dyn",
    # PV system (wird in 'H' ignoriert)
    "tilt_deg": 30.0,
    "azimuth_deg": 180.0,
    "dc_kwp": 10.0,
    "ac_kw": 10.0,
    "gamma_pdc": -0.003,
    "wind_speed_mps": 1.0,
    "degradation": 0.005,
    "capex_eur": 13000.0,
    "opex_rate": 0.01,
    # Battery parameters (werden in 'H' und 'H-PV' ignoriert)
    "batt_capex_per_kwh": 500.0,
    "batt_lifetime_years": 10.0,
    "max_batt_limit_kwh": 20.0,
    "batt_P_ch_max_kw": 5.0,
    "batt_P_dis_max_kw": 5.0,
    "batt_eta_ch": 0.95,
    "batt_eta_dis": 0.95,
    "batt_soc0_frac": 0.0,
    # Economics (Defaults)
    "power_price_eur_per_kwh": 0.396,
    "price_escalation": 0.02,
    "feed_in_price_eur_per_kwh": 0.0778,
    "discount_rate": 0.0327,
    "years": 20,
    "grid_power_limit_kw": 30,
    # Solver
    "lp_solver": "highs",
    "solver_tee": False,
    # Paths
    "path_solar": "data/produkt_st_stunde_19451231_20251231_03987.txt",
    "path_weather": "data/produkt_tu_stunde_20240731_20260131_04300.txt",
    "path_spot_prices": "data/strompreise26stunden.csv",
}

# --- SCENARIOS (Überschreiben nur das, was abweicht) ---
SCENARIOS = {
    "Standard Household": {
        # Nutzt exakt die BASE_CONFIG
    },
    "S2_lower_price": {
        "power_price_eur_per_kwh": 0.30,
    },
    "Balkonkraftwerk": {
        "discount_rate": 0.05,
        "tilt_deg": 30,
        "dc_kwp": 0.8,  # Balkonkraftwerk Anpassung
        "ac_kw": 0.6,
        "annual_kwh": 3000,
        "feed_in_price_eur_per_kwh": 0.0,  # Keine Vergütung
        "capex_eur": 600,
        "years": 10,
    },
}


def get_config(scenario: str) -> dict:
    if scenario not in SCENARIOS:
        raise KeyError(f"Unknown scenario '{scenario}'. Available: {list(SCENARIOS)}")

    # 1. Base Copy
    cfg = BASE_CONFIG.copy()

    # 2. Scenario Overrides anwenden
    cfg.update(SCENARIOS[scenario])
    cfg["scenario_name"] = scenario

    return cfg
