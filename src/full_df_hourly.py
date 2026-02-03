import pandas as pd


def build_df_hourly(
    spotprice: pd.DataFrame, demand: pd.DataFrame, generation: pd.DataFrame
) -> pd.DataFrame:

    # 1. Kopien erstellen
    df_p = spotprice.copy()
    df_d = demand.copy()
    df_g = generation.copy()

    # 2. Zeitzonen & Duplikate bereinigen
    clean_dfs = []

    # Wir iterieren durch alle drei DFs, um sie identisch zu behandeln
    for df in [df_p, df_d, df_g]:

        # A) Zeitzone fixen
        if df.index.tz is None:
            # Annahme: Rohdaten sind UTC
            df.index = df.index.tz_localize("UTC").tz_convert("Europe/Berlin")
        else:
            df.index = df.index.tz_convert("Europe/Berlin")

        # B) Nur numerische Spalten behalten (verhindert Fehler beim Mean)
        df = df.select_dtypes(include="number")

        # Falls durch Zeitumstellung zwei 02:00 Werte existieren, werden sie gemittelt.
        df = df.resample("1h").mean()

        # Sicherheitsnetz: Falls resample versagt (selten), erzwingen wir Einzigartigkeit
        if df.index.duplicated().any():
            print("Warnung: Duplikate gefunden und entfernt!")
            df = df.groupby(level=0).mean()

        clean_dfs.append(df)

    # Entpacken der bereinigten DFs
    df_p, df_d, df_g = clean_dfs

    # 3. Zusammenfügen (jetzt sicher, da Indizes unique sind)
    df_all = pd.concat([df_p, df_d, df_g], axis=1, join="inner")

    # 5. Aufräumen (Hilfsspalten löschen)
    # Entfernt poa, dni, temps etc., falls sie noch da sind
    cols_to_drop = [
        "poa_wm2",
        "dni_wm2",
        "temp_air_C",
        "temp_cell_C",
        "poa_global",
        "dni",
        "ghi",
        "dhi",
    ]
    # intersection prüft erst, was wirklich da ist, um Fehler zu vermeiden
    cols_present = df_all.columns.intersection(cols_to_drop)
    df_all = df_all.drop(columns=cols_present)

    return df_all
