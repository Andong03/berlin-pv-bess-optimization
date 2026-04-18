import pandas as pd
import matplotlib.pyplot as plt


def load_solar(path: str, year: int) -> pd.DataFrame:
    df = pd.read_csv(path, sep=";", skipinitialspace=True)

    # 1. Zeitstempel parsen (Wir nutzen MESS_DATUM, da dies reines UTC ist)
    # Format bei DWD Solar ist meist YYYYMMDDHH:MM
    df["t"] = pd.to_datetime(df["MESS_DATUM"], format="%Y%m%d%H:%M", errors="coerce")

    # Auf ganze Stunden runden
    df["t"] = df["t"].dt.round("1h")

    # 2. Erst UTC zuweisen, dann nach Berlin konvertieren
    df = df.set_index("t")
    df.index = df.index.tz_localize("UTC").tz_convert("Europe/Berlin")

    # 3. Dynamischer Filter über das übergebene Jahr
    df = df[df.index.year == year].sort_index()

    # --- DEBUG-CHECK 1: Zeilenanzahl prüfen ---
    print(f"🔍 [Solar-Daten] Zeilen nach Jahres-Filter ({year}): {len(df)}")

    # Nur benötigte Spalten behalten
    solar = df[["FG_LBERG", "FD_LBERG", "ZENIT"]].copy()

    # --- DEBUG-CHECK 2: Fehlerwerte zählen ---
    error_count = solar.isin([-999, -9999, -1000]).sum().sum()
    if error_count > 0:
        print(
            f"⚠️ Warnung [Solar-Daten]: {error_count} fehlerhafte Werte (-999 etc.) gefunden. Sie werden durch NaN ersetzt."
        )

    # Fehlerwerte (-999) durch NaN ersetzen
    for c in ["FG_LBERG", "FD_LBERG", "ZENIT"]:
        solar[c] = solar[c].replace([-999, -9999, -1000], pd.NA).astype("Float64")

    # Einheiten umrechnen: DWD J/cm² (hourly sum) -> W/m² (hourly mean)
    factor = 2.7777777778
    solar["global_irr"] = (solar["FG_LBERG"] * factor).astype("Float64")
    solar["diffuse_irr"] = (solar["FD_LBERG"] * factor).astype("Float64")
    solar["zenith_deg"] = solar["ZENIT"].astype("Float64")

    # Nur die neuen Spalten behalten
    solar = solar[["global_irr", "diffuse_irr", "zenith_deg"]]

    # --- ROBUSTE INTERPOLATION ---
    target_cols = ["global_irr", "diffuse_irr", "zenith_deg"]

    # 1. Zählen der fehlenden Werte vor der Korrektur
    nan_count = solar[target_cols].isna().sum().sum()

    # 2. NaNs beheben: Interpolieren, dann Ränder auffüllen, Rest zu 0
    solar[target_cols] = (
        solar[target_cols].interpolate(method="linear").ffill().bfill().fillna(0)
    )

    # 3. Kurze Info-Ausgabe
    if nan_count > 0:
        print(
            f"INFO: {nan_count} fehlende Solar-Datenpunkte werden automatisch ergänzt."
        )

    return solar


if __name__ == "__main__":
    PATH = "data/solar/Solar_Berlin.txt"  # Pfad anpassen

    TEST_YEAR = 2023
    solar = load_solar(PATH, TEST_YEAR)

    # Zeilenanzahl und die ersten Zeilen ausgeben
    print(f"Gesamtzeilen im Output: {len(solar)}")
    print(solar.head())

    solar["global_irr"].plot()
    plt.title(f"Global irradiation ({TEST_YEAR})")
    plt.xlabel("Time")
    plt.ylabel("Global Irradiance (W/m²)")
    plt.tight_layout()
    plt.show()
