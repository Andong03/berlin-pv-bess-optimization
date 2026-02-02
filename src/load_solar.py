import pandas as pd
import matplotlib.pyplot as plt

# Returns dataframe with hourly FG_LBERG (W/m2)  FD_LBERG" (W/m2) and "ZENIT" (degrees)


def load_solar_2025(path: str) -> pd.DataFrame:
    df = pd.read_csv(path, sep=";", skipinitialspace=True)

    df["t"] = pd.to_datetime(
        df["MESS_DATUM_WOZ"], format="%Y%m%d%H:%M", errors="coerce"
    )
    df = df[(df["t"] >= "2025-01-01") & (df["t"] < "2026-01-01")]

    solar = df[["t", "FG_LBERG", "FD_LBERG", "ZENIT"]].set_index("t").sort_index()

    # Zeitzonenprobleme beheben
    solar.index = solar.index.tz_localize(
        "Europe/Berlin", ambiguous="NaT", nonexistent="shift_forward"
    )

    # NaT rauswerfen (falls ambiguous)
    solar = solar[~solar.index.isna()].sort_index()

    # Falls trotzdem Duplikate übrig bleiben: aggregieren
    solar = solar.groupby(level=0).mean().sort_index()

    # Zeitzonenprobleme beheben fertig

    for c in ["FG_LBERG", "FD_LBERG", "ZENIT"]:
        solar[c] = solar[c].replace([-999, -9999, -1000], pd.NA).astype("Float64")

    solar["FG_LBERG"] = solar["FG_LBERG"].interpolate(limit=2)
    solar["FD_LBERG"] = solar["FD_LBERG"].interpolate(limit=2)
    solar["ZENIT"] = solar["ZENIT"].interpolate(limit=2)

    # Einheiten umrechnen: DWD J/cm² (hourly sum) -> W/m² (hourly mean)
    factor = 2.7777777778
    solar["global_irr"] = (solar["FG_LBERG"] * factor).astype("Float64")
    solar["diffuse_irr"] = (solar["FD_LBERG"] * factor).astype("Float64")
    solar["zenith_deg"] = solar["ZENIT"].astype("Float64")

    # Nur die neuen Spalten behalten
    solar = solar[["global_irr", "diffuse_irr", "zenith_deg"]]

    # Fehlermeldung, falls noch NaNs vorhanden sind
    na_counts = solar.isna().sum()
    if int(na_counts.sum()) > 0:
        raise ValueError(
            f"Solar data still contains NaNs after interpolation/conversion: {na_counts.to_dict()}"
        )

    return solar


if __name__ == "__main__":

    PATH = "data/produkt_st_stunde_19451231_20251231_03987.txt"  # anpassen
    # station potsdam, weil es nichts in Berlin gab, nummer: 03987
    # https://opendata.dwd.de/climate_environment/CDC/observations_germany/climate/hourly/solar/

    solar = load_solar_2025(PATH)

    print(solar.head(10))

    solar["global_irr"].plot()
    plt.title("Global irradiation (2025)")
    plt.xlabel("Time")
    plt.ylabel("FG_LBERG")
    plt.tight_layout()
    plt.show()
