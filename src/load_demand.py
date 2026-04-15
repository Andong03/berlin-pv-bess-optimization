# src/load_demand.py

import pandas as pd
from demandlib import bdew


def load_demand(
    year: int,
    tz: str,
    annual_kwh: float,
    profile: str,  # Geändert von "h0_dyn" auf "h0" zur Fehlervermeidung
) -> pd.DataFrame:
    """
    Berechnet ein stündliches Haushalts-Lastprofil.
    Wird dynamisch über die Parameter aus der Config gesteuert.
    """
    # 1. Profil für das übergebene Jahr mathematisch generieren
    e_slp = bdew.ElecSlp(year=year)
    p15 = e_slp.get_scaled_power_profiles({profile: annual_kwh}, conversion_factor=4)
    s15 = p15[profile]

    # 2. Zeitzonen-Management (mit der tz aus der Config)
    idx = pd.DatetimeIndex(s15.index)
    if idx.tz is None:
        idx = idx.tz_localize(tz, ambiguous="NaT", nonexistent="shift_forward")
    else:
        idx = idx.tz_convert(tz)

    s15.index = idx

    # 3. Fehlerhafte DST-Stunden (Sommer-/Winterzeit) bereinigen
    s15 = s15[~s15.index.isna()].sort_index()

    # 4. Auf 1 Stunde aggregieren (Mittelwert der Leistung in kW)
    demand = s15.resample("1h").mean()

    # In case a single hour is missing after DST handling, fill it
    demand = demand.interpolate(limit=2)

    return pd.DataFrame({"demand": demand})


if __name__ == "__main__":
    import matplotlib.pyplot as plt

    # --- Testaufruf mit Parametern (wie es später die Main macht) ---
    TEST_YEAR = 2025
    TEST_TZ = "Europe/Berlin"

    demand = load_demand(year=TEST_YEAR, tz=TEST_TZ, annual_kwh=3500, profile="h0_dyn")

    print(demand.head())

    # Plot der ersten Januar-Woche zur Kontrolle
    demand.loc[f"{TEST_YEAR}-01-13":f"{TEST_YEAR}-01-21", "demand"].plot()
    plt.title(f"Standard Household Demand {TEST_YEAR} ({TEST_TZ})")
    plt.ylabel("Demand (kW)")
    plt.tight_layout()
    plt.show()
