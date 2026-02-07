import pandas as pd


def build_df_hourly(
    spotprice: pd.DataFrame, demand: pd.DataFrame, generation: pd.DataFrame
) -> pd.DataFrame:

    # 1. Kopien erstellen
    df_p = spotprice.copy()
    df_d = demand.copy()
    df_g = generation.copy()

    names = {0: "Price", 1: "Demand", 2: "Gen"}
    clean_dfs = []

    # 2. Zeitzonen, Duplikate & Lücken bereinigen
    for i, df in enumerate([df_p, df_d, df_g]):
        # A) Zeitzone
        if df.index.tz is None:
            df.index = df.index.tz_localize("UTC").tz_convert("Europe/Berlin")
        else:
            df.index = df.index.tz_convert("Europe/Berlin")

        # B) Nur numerisch & Resampling (1h)
        df = df.select_dtypes(include="number").resample("1h").mean()

        # C) Kurzes Reporting & Interpolation
        for col in df.columns:
            missing_count = df[col].isna().sum()
            if missing_count > 0:
                # Interpolation wird immer durchgeführt für die Datenintegrität
                df[col] = df[col].interpolate(method="linear", limit_direction="both")

                # Ausgabe nur, wenn es mehr als 2 Werte sind (> 2)
                if missing_count > 2:
                    print(
                        f"-> {names[i]} ('{col}'): {missing_count} gaps interpolated."
                    )

        clean_dfs.append(df)

    # 3. Zusammenfügen
    df_p, df_d, df_g = clean_dfs
    df_all = pd.concat([df_p, df_d, df_g], axis=1, join="inner")

    # 4. Spalten-Cleanup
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
    df_all = df_all.drop(columns=df_all.columns.intersection(cols_to_drop))

    return df_all.fillna(0.0)
