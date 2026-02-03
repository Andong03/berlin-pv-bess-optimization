# src/pv_generation.py

from load_solar import load_solar_2025
from load_weather import load_weather_2025

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import pvlib


def compute_pv_generation(
    solar: pd.DataFrame,  # index; cols: global_irr (W/m²), diffuse_irr (W/m²)
    weather: pd.DataFrame,  # index; col: TT_TU (°C)
    *,
    lat: float = 52.5200,
    lon: float = 13.4050,
    tz: str = "Europe/Berlin",
    tilt_deg: float = 30.0,
    azimuth_deg: float = 180.0,
    dc_kwp: float = 10.0,
    ac_kw: float = 10.0,
    gamma_pdc: float = -0.003,
    wind_speed_mps: float = 1.0,
) -> pd.DataFrame:
    """
    Returns a DataFrame with generation (kW) and a few helpful intermediate columns.
    Uses pvlib PVWatts. DNI is computed robustly to avoid winter spikes.
    """

    df = solar[["global_irr", "diffuse_irr"]].join(
        weather[["temperature"]], how="inner"
    )

    df = df.rename(columns={"temperature": "temp_air_C"})

    ghi = df["global_irr"].clip(lower=0)
    dhi = df["diffuse_irr"].clip(lower=0)

    # Solar position from location (Berlin default)
    loc = pvlib.location.Location(lat, lon, tz=tz)
    solpos = loc.get_solarposition(df.index)

    # Robust DNI from GHI/DHI (avoid divide-by-small-cos at low sun)
    cosz = np.cos(np.deg2rad(solpos["zenith"]))
    dni = (ghi - dhi) / cosz

    dni = dni.where(cosz > 0.1, 0)  # zenith > ~84° -> 0
    dni = dni.where(ghi >= dhi, 0)  # no negative beam component
    dni = dni.clip(lower=0, upper=1100)

    # Plane-of-array irradiance (W/m²)
    poa = pvlib.irradiance.get_total_irradiance(
        surface_tilt=tilt_deg,
        surface_azimuth=azimuth_deg,
        solar_zenith=solpos["zenith"],
        solar_azimuth=solpos["azimuth"],
        dni=dni,
        ghi=ghi,
        dhi=dhi,
    )["poa_global"].clip(lower=0)

    # Cell temperature (°C)
    temp_cell = pvlib.temperature.faiman(
        poa_global=poa,
        temp_air=df["temp_air_C"],
        wind_speed=wind_speed_mps,
    )

    # PVWatts DC/AC power
    pdc0 = dc_kwp * 1000.0
    pac0 = ac_kw * 1000.0

    pdc = pvlib.pvsystem.pvwatts_dc(
        poa, temp_cell, pdc0=pdc0, gamma_pdc=gamma_pdc
    ).clip(lower=0)
    pac = pd.Series(
        pvlib.inverter.pvwatts(pdc.to_numpy(), pdc0=pac0),
        index=pdc.index,
    ).clip(lower=0)

    out = pd.DataFrame(
        {
            "generation": pac / 1000.0,
            "poa_wm2": poa,
            "dni_wm2": dni,
            "temp_air_C": df["temp_air_C"],
            "temp_cell_C": temp_cell,
        },
        index=df.index,
    )

    # Duplikate (DST) entfernen/aggregieren -> Index wird eindeutig
    out = out.groupby(level=0).mean().sort_index()

    return out


#################################################

if __name__ == "__main__":

    solar = load_solar_2025("data/produkt_st_stunde_19451231_20251231_03987.txt")
    wheather = load_weather_2025("data/produkt_tu_stunde_20240731_20260131_04300.txt")

    pv = compute_pv_generation(solar, wheather)

    # pv ist dein DataFrame aus der Funktion (Index = DatetimeIndex)
    # 1) Monatlicher Durchschnitt (kW)
    pv_month = pv["generation"].resample("MS").mean()

    # 2) Einzelmonate (alle Stundenwerte)
    pv_jan = pv.loc["2025-01", "generation"]
    pv_apr = pv.loc["2025-04", "generation"]
    pv_jun = pv.loc["2025-06", "generation"]

    fig, axes = plt.subplots(2, 2, figsize=(12, 8))

    # oben links: Monatsmittel
    pv_month.plot(ax=axes[0, 0])
    axes[0, 0].set_title("Monthly mean PV AC power (kW) - 2025")
    axes[0, 0].set_xlabel("Month")
    axes[0, 0].set_ylabel("kW")

    # oben rechts: Januar
    pv_jan.plot(ax=axes[0, 1])
    axes[0, 1].set_title("PV AC power (kW) - January 2025")
    axes[0, 1].set_xlabel("Time")
    axes[0, 1].set_ylabel("kW")

    # unten links: April
    pv_apr.plot(ax=axes[1, 0])
    axes[1, 0].set_title("PV AC power (kW) - April 2025")
    axes[1, 0].set_xlabel("Time")
    axes[1, 0].set_ylabel("kW")

    # unten rechts: Juni
    pv_jun.plot(ax=axes[1, 1])
    axes[1, 1].set_title("PV AC power (kW) - June 2025")
    axes[1, 1].set_xlabel("Time")
    axes[1, 1].set_ylabel("kW")

    plt.tight_layout()
    plt.show()

    print(pv["generation"].max())
    print(pv.loc["2025-01", "generation"].gt(0.1).sum())

    pv.loc["2025-01-13":"2025-01-14", "generation"].plot()
    plt.show()

    d = solar.loc["2025-01-10":"2025-01-20"]

    d[["global_irr", "diffuse_irr"]].plot()
    plt.title("Solar inputs (W/m²) 13–14 Jan 2025")
    plt.ylabel("W/m²")
    plt.show()

    print("max global_irr:", d["global_irr"].max())
    print("max diffuse_irr:", d["diffuse_irr"].max())
