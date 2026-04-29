import numpy as np
import pandas as pd
import pvlib


def compute_pv_generation(df: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    lat = cfg["lat"]
    lon = cfg["lon"]
    tz = cfg["tz"]
    tilt_deg = cfg["tilt_deg"]
    azimuth_deg = cfg["azimuth_deg"]
    dc_kwp = cfg["dc_kwp"]
    ac_kw = cfg["ac_kw"]
    gamma_pdc = cfg["gamma_pdc"]
    wind_speed_mps = cfg.get("wind_speed_mps", 1.0)

    # Daten aus dem synchronisierten DataFrame ziehen
    ghi = df["global_irr"].clip(lower=0)
    dhi = df["diffuse_irr"].clip(lower=0)
    temp_air = df["temperature"]

    # Solar position from location
    loc = pvlib.location.Location(lat, lon, tz=tz)
    solpos = loc.get_solarposition(df.index)

    # Robust DNI calculation
    cosz = np.cos(np.deg2rad(solpos["zenith"]))
    dni = (ghi - dhi) / cosz
    dni = dni.where(cosz > 0.1, 0)
    dni = dni.where(ghi >= dhi, 0)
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
        temp_air=temp_air,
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

    # DataFrame kopieren und die generierten Werte anhängen
    df["generation"] = pac / 1000.0

    return df
