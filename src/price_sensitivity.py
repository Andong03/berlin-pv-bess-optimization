# src/price_sensitivity.py
import numpy as np
import pandas as pd


def apply_price_sensitivity(
    df: pd.DataFrame, cfg: dict, sens_params: dict, power_price_eur_per_kwh: float
) -> tuple[np.ndarray, float]:
    """
    Wendet die mathematischen Sensitivitäten (Level, Spread, Kannibalisierung)
    auf den Spotpreis und den fixen Strompreis an.
    """
    p = df["spotprice"].to_numpy(dtype=float)
    p_mean = np.mean(p)

    # 1. Volatilität (alpha) und absolutes Level (dp) anpassen
    # Der Durchschnitt von p_new ist hier exakt: p_mean + dp
    p_new = p_mean + sens_params["alpha"] * (p - p_mean) + sens_params["dp"]

    # Fixen Importpreis ebenfalls um dp anpassen (isoliert den Effekt)
    new_fix_power_price = power_price_eur_per_kwh + sens_params["dp"]

    # 2. Kannibalisierung (gamma) anwenden
    if sens_params.get("gamma", 0.0) != 0 and "generation" in df.columns:
        pv_gen = df["generation"].to_numpy(dtype=float)
        pv_max = float(cfg.get("dc_kwp", 10.0))

        if pv_max > 0:
            cannibalization_factor = 1.0 - sens_params["gamma"] * (pv_gen / pv_max)

            # Logik-Trennung: Positive Preise sinken, Negative werden verstärkt
            p_new = np.where(
                p_new > 0,
                p_new * cannibalization_factor,
                p_new / cannibalization_factor,
            )

            # KORREKTUR: Wir wollen den Durchschnitt bei (p_mean + dp) halten.
            # Dein Entwurf rechnete 'np.mean(p_new) - p_mean', was das 'dp' entfernen würde.
            target_mean = p_mean + sens_params["dp"]
            avg_delta = np.mean(p_new) - target_mean

            # Korrigieren, damit der Durchschnitt trotz Kannibalisierung
            # exakt beim Zielwert (Original + dp) bleibt.
            p_new = p_new - avg_delta

    return p_new, new_fix_power_price
