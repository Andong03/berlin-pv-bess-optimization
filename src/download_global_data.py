import pvlib
import pandas as pd
import os

# --- STANDORTE & ZEITZONEN ---
CITIES = {
    "Berlin": {"lat": 52.5200, "lon": 13.4050, "tz": "Europe/Berlin"},
    "San_Francisco": {"lat": 37.7749, "lon": -122.4194, "tz": "America/Los_Angeles"},
    "Tokyo": {"lat": 35.6762, "lon": 139.6503, "tz": "Asia/Tokyo"},
    "Shanghai": {"lat": 31.2304, "lon": 121.4737, "tz": "Asia/Shanghai"},
}


def fetch_and_save_data(
    city_name,
    year=2023,
    nrel_api_key="GzHq3nXmHEeXaamkjMykc8ZZHPYZOn7ELIimbC6O",
    email="zuehlke.adrian@gmail.com",
):
    os.makedirs("data", exist_ok=True)
    lat = CITIES[city_name]["lat"]
    lon = CITIES[city_name]["lon"]
    tz = CITIES[city_name]["tz"]

    filename = f"data/{city_name.lower()}_{year}.csv"
    print(f"Lade Daten für {city_name}...")

    # NREL für USA (San Francisco) - Aktualisiert auf PSM4
    if city_name == "San_Francisco":
        df, _ = pvlib.iotools.get_nsrdb_psm4_conus(
            latitude=lat,
            longitude=lon,
            api_key=nrel_api_key,
            email=email,
            year=year,
            time_step=60,
            leap_day=False,
        )
        # NREL Spalten heißen dank automatischem Mapping bereits korrekt
        df = df[["ghi", "dni", "dhi", "temp_air", "wind_speed"]]

    # PVGIS für den Rest der Welt (Berlin, Asien)
    else:
        df, _, _, _ = pvlib.iotools.get_pvgis_hourly(
            latitude=lat,
            longitude=lon,
            start=year,
            end=year,
            components=True,
            surface_tilt=0,
            surface_azimuth=0,
        )
        # PVGIS Spalten standardisieren
        df = df.rename(
            columns={
                "G(h)": "ghi",
                "Gb(n)": "dni",
                "Gd(h)": "dhi",
                "T2m": "temp_air",
                "WS10m": "wind_speed",
            }
        )
        df = df[["ghi", "dni", "dhi", "temp_air", "wind_speed"]]

    # Zeitzone explizit setzen
    if df.index.tz is None:
        df.index = df.index.tz_localize("UTC")
    df.index = df.index.tz_convert(tz)

    df.to_csv(filename)
    print(f"✅ Gespeichert unter {filename}")


if __name__ == "__main__":
    fetch_and_save_data("San_Francisco", year=2023)
