# src/price_sensitivity.py
import numpy as np
import pandas as pd


def apply_price_sensitivity(
    df: pd.DataFrame, cfg: dict, sens_params: dict
) -> np.ndarray:
    """
    Wendet die mathematischen Sensitivitäten (Level, Spread, Kannibalisierung)
    auf den Spotpreis an.
    """
    p = df["spotprice"].to_numpy(dtype=float)
    p_mean = np.mean(p)

    # 1. Volatilität (alpha) und absolutes Level (dp) anpassen
    p_new = p_mean + sens_params["alpha"] * (p - p_mean) + sens_params["dp"]

    # 2. Kannibalisierung (gamma) anwenden
    # Prüft, ob gamma > 0 ist und die PV-Generierung bereits berechnet wurde
    if sens_params.get("gamma", 0.0) > 0 and "generation" in df.columns:
        pv_gen = df["generation"].to_numpy(dtype=float)
        pv_max = float(
            cfg.get("dc_kwp", 10.0)
        )  # Nutzt die korrekte PV-Größe aus config

        if pv_max > 0:
            cannibalization_factor = 1.0 - sens_params["gamma"] * (pv_gen / pv_max)
            p_new = p_new * cannibalization_factor

    return p_new
