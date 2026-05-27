import numpy as np

# src/config.py

# ==========================================
# BASE CONFIGURATION (inkl. Standort Berlin)
# ==========================================
BASE_CONFIG = {
    # --- Time & Location ---
    "year": 2025,
    "location_name": "Berlin",
    "tz": "Europe/Berlin",
    "lat": 52.5200,
    "lon": 13.4050,
    # --- Data Paths ---
    "path_solar": "data/solar/Solar_Berlin.txt",
    "path_temperature": "data/temperature/Temperature_Berlin.txt",
    "path_spot_prices": "data/prices/Prices_Berlin_Europe.csv",
    # --- Demand ---
    "annual_kwh": 7000.0,
    "profile": "h0_dyn",
    # --- PV System ---
    "tilt_deg": 30.0,
    "azimuth_deg": 180.0,
    "dc_kwp": 10.0,
    "ac_kw": 10.0,
    "gamma_pdc": -0.003,
    "wind_speed_mps": 1.0,
    "capex_eur": 13000.0,
    "pv_opex_rate": 0.015,
    "feed_in_limit_factor": 0.6,
    # --- Battery Parameters ---
    "batt_capex_per_kwh": 500.0,
    "batt_lifetime_years": 10.0,
    "max_batt_limit_kwh": 20.0,
    "batt_P_ch_max_kw": 5.0,
    "batt_P_dis_max_kw": 5.0,
    "batt_eta_ch": 0.95,
    "batt_eta_dis": 0.95,
    "batt_soc_min_frac": 0.10,  # 10% minimaler SoC
    "batt_soc_max_frac": 0.90,  # 90% maximaler SoC
    # --- Grid & Economics ---
    "grid_power_limit_kw": 30.0,
    "discount_rate": 0.025,
    "project_lifetime_years": 20,
    # --- Regulatory Settings & Base Prices ---
    "power_price_eur_per_kwh": 0.37,
    "feed_in_price_eur_per_kwh": 0.0778,
    "grid_fee_eur_per_kwh": 0.23,
    # --- Solver ---
    "lp_solver": "highs",
    "solver_tee": False,
}

# ==========================================
# HARDWARE CASES
# (Überschreiben nur das, was vom Standardhaushalt abweicht)
# ==========================================
HARDWARE_CASES = {
    "Standard Household": {
        # Nutzt exakt die BASE_CONFIG
    },
    "Balkonkraftwerk": {
        "discount_rate": 0.05,
        # Here ther could be new parameters for simulation extenstion
    },
}

# ==========================================
# SENSITIVITIES DEFINITION (Manuelle Cases)
# ==========================================
SENSITIVITIES = {
    "Base": {"dp": 0.0, "alpha": 1.0, "gamma": 0.0},
    "High_Level": {"dp": 0.05, "alpha": 1.0, "gamma": 0.0},
    "High_Volatility": {"dp": 0.0, "alpha": 1.5, "gamma": 0.0},
    "High_Cannibalization": {"dp": 0.0, "alpha": 1.0, "gamma": 0.3},
    "Composite_Future": {"dp": -0.02, "alpha": 1.3, "gamma": 0.2},
}

# ==========================================
# 1D SENSITIVITY RANGES (NEU)
# ==========================================
SENSITIVITY_1D_RANGES = {
    # dp: -5 Cent bis +10 Cent in 11 Schritten
    "dp": {"min": -0.05, "max": 0.10, "steps": 11},
    # alpha: Normal bis Doppelte Volatilität (200%) in 16 Schritten
    "alpha": {"min": 0.5, "max": 2.0, "steps": 16},
    # gamma: Keine bis 50% Kannibalisierung in 6 Schritten
    "gamma": {"min": -0.6, "max": 0.6, "steps": 13},
}


def generate_1d_sensitivities():
    """
    Erstellt die 1D-Szenarien (ceteris paribus). Einer der Parameter
    variiert über den Range, die anderen bleiben strikt auf ihren Base-Werten.
    """
    base_dp = SENSITIVITIES["Base"]["dp"]
    base_alpha = SENSITIVITIES["Base"]["alpha"]
    base_gamma = SENSITIVITIES["Base"]["gamma"]

    runs = {}

    # 1. DP Sweep
    cfg_dp = SENSITIVITY_1D_RANGES["dp"]
    for val in np.linspace(cfg_dp["min"], cfg_dp["max"], cfg_dp["steps"]):
        name = f"Sweep_DP_dp_{val:.3f}_alpha_{base_alpha:.2f}_gamma_{base_gamma:.2f}"
        runs[name] = {"dp": val, "alpha": base_alpha, "gamma": base_gamma}

    # 2. Alpha Sweep
    cfg_alpha = SENSITIVITY_1D_RANGES["alpha"]
    for val in np.linspace(cfg_alpha["min"], cfg_alpha["max"], cfg_alpha["steps"]):
        name = f"Sweep_Alpha_dp_{base_dp:.3f}_alpha_{val:.2f}_gamma_{base_gamma:.2f}"
        runs[name] = {"dp": base_dp, "alpha": val, "gamma": base_gamma}

    # 3. Gamma Sweep
    cfg_gamma = SENSITIVITY_1D_RANGES["gamma"]
    for val in np.linspace(cfg_gamma["min"], cfg_gamma["max"], cfg_gamma["steps"]):
        name = f"Sweep_Gamma_dp_{base_dp:.3f}_alpha_{base_alpha:.2f}_gamma_{val:.2f}"
        runs[name] = {"dp": base_dp, "alpha": base_alpha, "gamma": val}

    return runs


# Hänge die automatisch generierten 1D Runs an das SENSITIVITIES Dictionary an
SENSITIVITIES.update(generate_1d_sensitivities())


# ==========================================
# CONFIG GETTER
# ==========================================
def get_config(hardware_case: str) -> dict:
    """
    Kombiniert die Basis-Konfiguration mit dem gewählten Hardware-Case.
    Der Standort ist nun fest in der Base-Config verankert.
    """
    if hardware_case not in HARDWARE_CASES:
        raise KeyError(
            f"Unknown hardware case '{hardware_case}'. Available: {list(HARDWARE_CASES)}"
        )

    # 1. Base Copy (Holt alle Defaults inkl. Standort Berlin)
    cfg = BASE_CONFIG.copy()

    # 2. Hardware Overrides anwenden
    cfg.update(HARDWARE_CASES[hardware_case])
    cfg["hardware_case"] = hardware_case

    return cfg
