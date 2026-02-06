# src/config.py

BASE = {
    # Location / PV geometry
    "lat": 52.5200,
    "lon": 13.4050,
    "tz": "Europe/Berlin",
    "tilt_deg": 30.0,
    "azimuth_deg": 180.0,
    # System
    "dc_kwp": 10.0,
    "ac_kw": 10.0,
    "gamma_pdc": -0.003,
    "wind_speed_mps": 1.0,
    "degradation": 0.000,  # 0.5% pro Jahr
    # Demand
    "annual_kwh": 7000.0,
    "profile": "h0_dyn",
    # Economics (defaults)
    "power_price_eur_per_kwh": 0.396,  # fixed price scenario
    "price_escalation": 0.02,
    "eeg_fit_eur_per_kwh": 0.0778,
    "capex_eur": 13000.0,
    "opex_rate": 0.01,
    "discount_rate": 0.0327,
    "years": 20,
    # Paths
    "path_solar": "data/produkt_st_stunde_19451231_20251231_03987.txt",
    "path_weather": "data/produkt_tu_stunde_20240731_20260131_04300.txt",
    "path_spot_prices": "data/strompreise26stunden.csv",
}

SCENARIOS = {
    "S1_fixed_price_no_battery": {
        # nutzt BASE unverändert
    },
    "S2_lower_price": {
        "power_price_eur_per_kwh": 0.30,
    },
    "S3_higher_fit": {
        "eeg_fit_eur_per_kwh": 0.10,
    },
    "S4_battery_placeholder": {
        # später: battery params
        # "battery_kwh": 5.0,
        # "battery_kw": 2.5,
    },
    "different interest": {
        "discount_rate": 0.07,
    },
    "Balkonkraftwerk": {
        "discount_rate": 0.05,
        "tilt_deg": 45,
        "dc_kwp": 0.3,
        "ac_kw": 0.3,
        "annual_kwh": 2000,
        "eeg_fit_eur_per_kwh": 0.08,
        "capex_eur": 400,
        "years": 8,
    },
}


def get_config(name: str) -> dict:
    if name not in SCENARIOS:
        raise KeyError(f"Unknown scenario '{name}'. Available: {list(SCENARIOS)}")
    cfg = BASE.copy()
    cfg.update(SCENARIOS[name])
    return cfg
