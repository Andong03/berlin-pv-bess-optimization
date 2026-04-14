# src/config.py

# --- Hardware / system cases (what is installed) ---
TECHNICAL_CASES = {
    # Household only (no PV, no battery)
    "H": {
        "pv_enabled": False,  # no pv
        "battery_enabled": False,  # no battery
        # Location (for consistency / demand timezone)
        "lat": 52.5200,
        "lon": 13.4050,
        "tz": "Europe/Berlin",
        # Demand
        "annual_kwh": 7000.0,
        "profile": "h0_dyn",
        # Economics (defaults)
        "power_price_eur_per_kwh": 0.396,
        "price_escalation": 0.02,
        "feed_in_price_eur_per_kwh": 0.0778,  # not used without PV export
        "capex_eur": 0.0,
        "opex_rate": 0.0,
        "discount_rate": 0.0327,
        "degradation": 0,
        "years": 20,
        # Paths
        "path_solar": "data/produkt_st_stunde_19451231_20251231_03987.txt",
        "path_weather": "data/produkt_tu_stunde_20240731_20260131_04300.txt",
        "path_spot_prices": "data/strompreise26stunden.csv",
    },
    # Household + PV (no battery)
    "H-PV": {
        "pv_enabled": True,  # has PV
        # PV geometry
        "tilt_deg": 30.0,
        "azimuth_deg": 180.0,
        # PV system
        "dc_kwp": 10.0,
        "ac_kw": 10.0,
        "gamma_pdc": -0.003,
        "wind_speed_mps": 1.0,
        "degradation": 0.005,  # 0.5% pro Jahr
        # PV economics
        "capex_eur": 13000.0,
        "opex_rate": 0.01,
        # Battery
        "battery_enabled": False,
    },
    # Household + PV + Battery
    "H-PV-B": {
        "pv_enabled": True,  # has PV
        "battery_enabled": True,  # has Battery
        # PV geometry
        "tilt_deg": 30.0,
        "azimuth_deg": 180.0,
        # PV system
        "dc_kwp": 10.0,
        "ac_kw": 10.0,
        "gamma_pdc": -0.003,
        "wind_speed_mps": 1.0,
        "degradation": 0.005,  # 0.5% pro Jahr
        # PV economics
        "capex_eur": 13000.0,
        "opex_rate": 0.01,
        # Battery technical parameters
        "batt_E_max_kwh": 7.0,
        "batt_P_ch_max_kw": 3.0,
        "batt_P_dis_max_kw": 3.0,
        "soc_min_frac": 0.1,
        "soc_max_frac": 0.9,
        "batt_eta_ch": 0.95,
        "batt_eta_dis": 0.95,
        "batt_soc0_kwh": 3.5,
        "batt_enforce_cycle": True,
        # Battery economics / objective add-ons
        "batt_deg_cost_eur_per_kwh_throughput": 0.00,
        "lambda_peak_eur_per_kw": 0.0,
        "lambda_ramp_eur_per_kw": 0.0,
        "grid_power_limit_kw": 30,
        # Battery economics for size optimization
        "batt_capex_per_kwh": 500.0,  # Anschaffungskosten pro kWh (Beispiel: 500€)
        "batt_lifetime_years": 10.0,  # Erwartete Lebensdauer der Batterie
        "max_batt_limit_kwh": 20.0,  # Obergrenze für die Optimierung (damit er nicht unendlich baut)
        "batt_soc0_frac": 0.0,  # Start-SoC als Anteil von E_max (0.0 = leer)
        # Solver config (optional)
        "lp_solver": "highs",
        "solver_tee": False,
    },
}


# --- Scenario layer (prices, regulation, financing, etc.) ---
SCENARIOS = {
    "Standard Household": {
        # uses defaults from hardware case
    },
    "S2_lower_price": {
        "power_price_eur_per_kwh": 0.30,
    },
    "S3_higher_fit": {
        "feed_in_price_eur_per_kwh": 0.10,
    },
    "different interest": {
        "discount_rate": 0.07,
    },
    "Balkonkraftwerk": {
        "discount_rate": 0.05,
        "tilt_deg": 30,
        "dc_kwp": 0.3,
        "ac_kw": 0.3,
        "annual_kwh": 2000,
        "feed_in_price_eur_per_kwh": 0.08,
        "capex_eur": 400,
        "years": 8,
        "opex_rate": 0.01,
    },
}


def get_config(hardware_case: str, scenario: str) -> dict:
    if hardware_case not in TECHNICAL_CASES:
        raise KeyError(
            f"Unknown hardware_case '{hardware_case}'. Available: {list(TECHNICAL_CASES)}"
        )
    if scenario not in SCENARIOS:
        raise KeyError(f"Unknown scenario '{scenario}'. Available: {list(SCENARIOS)}")

    # Base is household only (H)
    cfg = TECHNICAL_CASES["H"].copy()

    # Apply hardware case overrides (H, H-PV, H-PV-B, ...)
    cfg.update(TECHNICAL_CASES[hardware_case])

    # Apply scenario overrides
    cfg.update(SCENARIOS[scenario])

    cfg["hardware_case"] = hardware_case
    cfg["scenario"] = scenario

    return cfg
