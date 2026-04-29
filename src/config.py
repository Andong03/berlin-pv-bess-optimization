# src/config.py

# --- BASE CONFIGURATION (Die "Maximale" Ausstattung) ---
BASE_CONFIG = {
    "year": 2025,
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
    "project_lifetime_years": 20,
    "grid_power_limit_kw": 10,
    # Solver
    "lp_solver": "highs",
    "solver_tee": False,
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
        "project_lifetime_years": 10,
    },
}

CASES = {
    "Berlin": {
        "tz": "Europe/Berlin",
        "lat": 52.5200,
        "lon": 13.4050,
        "path_solar": "data/solar/Solar_Berlin.txt",
        "path_temperature": "data/temperature/Temperature_Berlin.txt",
        "path_spot_prices": "data/prices/Prices_Berlin_Europe.csv",
    },
    "San Francisco": {
        "tz": "America/Los_Angeles",
        "lat": 37.6439,
        "lon": 122.2459,
        "path_solar": "data/solar/Solar_Berlin.txt",
        "path_temperature": "data/temperature/mock_temperature_san_fransisco.txt",
        "path_spot_prices": "data/prices/Prices_Berlin_Europe.csv",
    },
}

# src/config.py


def get_config(location: str, scenario: str) -> dict:
    """
    Kombiniert die Basis-Konfiguration mit dem gewählten Szenario
    und den spezifischen Standort-Daten.
    """
    if scenario not in SCENARIOS:
        raise KeyError(f"Unknown scenario '{scenario}'. Available: {list(SCENARIOS)}")
    if location not in CASES:
        raise KeyError(f"Unknown location '{location}'. Available: {list(CASES)}")

    # 1. Base Copy (Holt die Defaults)
    cfg = BASE_CONFIG.copy()

    # 2. Location Overrides anwenden (Überschreibt Zeitzone, Spalten, Jahre)
    cfg.update(CASES[location])
    cfg["location_name"] = location

    # 3. Scenario Overrides anwenden (Überschreibt Technik, Preise, etc.)
    cfg.update(SCENARIOS[scenario])
    cfg["scenario_name"] = scenario

    return cfg
