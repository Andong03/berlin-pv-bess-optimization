import pandas as pd
import matplotlib.pyplot as plt


# Returns a dataframe with hourly radiation information
# "global_irr" and "diffuse_irr" in W/m²
def load_solar(path: str) -> pd.DataFrame:
    df = pd.read_csv(path, sep=";", skipinitialspace=True)

    # 1. Zeitstempel parsen (Wir nutzen MESS_DATUM, da dies reines UTC ist)
    # Format bei DWD Solar ist meist YYYYMMDDHH:MM
    df["t"] = pd.to_datetime(df["MESS_DATUM"], format="%Y%m%d%H:%M", errors="coerce")

    # Auf ganze Stunden runden
    df["t"] = df["t"].dt.round("1h")
    df = df.set_index("t")
    df.index = df.index.tz_localize("UTC")

    # Nur benötigte Spalten behalten
    solar = df[["FG_LBERG", "FD_LBERG"]].copy()

    # Einheiten umrechnen: DWD J/cm² (hourly sum) -> W/m² (hourly mean)
    factor = 2.7777777778
    solar["global_irr"] = (solar["FG_LBERG"] * factor).astype("Float64")
    solar["diffuse_irr"] = (solar["FD_LBERG"] * factor).astype("Float64")

    # Nur die neuen Spalten behalten
    solar = solar[["global_irr", "diffuse_irr"]]

    return solar
