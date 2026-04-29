# src/load_demand.py

import pandas as pd
from demandlib import bdew


# Returns a dataframe with hourly load "demand" in kW
def load_demand(cfg) -> pd.DataFrame:

    year = cfg["year"]
    annual_kwh = cfg["annual_kwh"]
    profile = cfg["profile"]

    # 1. Profil für das übergebene Jahr mathematisch generieren
    e_slp = bdew.ElecSlp(year=year)
    p15 = e_slp.get_scaled_power_profiles({profile: annual_kwh}, conversion_factor=4)
    s15 = p15[profile]

    # 4. Auf 1 Stunde aggregieren (Mittelwert der Leistung in kW)
    demand = s15.resample("1h").mean()

    return pd.DataFrame({"demand": demand})
