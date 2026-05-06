import pandas as pd
import numpy as np
import matplotlib.pyplot as plt


# Returns a dataframe with hourly temerature "temperature" in Celsius
def load_temperature(path: str) -> pd.DataFrame:
    df_w = pd.read_csv(path, sep=";", skipinitialspace=True)
    # 1. Zeitstempel parsen
    df_w["t"] = pd.to_datetime(df_w["MESS_DATUM"], format="%Y%m%d%H")
    df_w = df_w.set_index("t")
    df_w.index = df_w.index.tz_localize("UTC")

    # 4. Spalten aufräumen
    df_w = df_w.rename(columns={"TT_TU": "temperature"})
    df_w = df_w[["temperature"]].sort_index()

    return df_w
