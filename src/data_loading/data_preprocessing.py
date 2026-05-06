import os
import pandas as pd


def preprocess_data(
    spotprice: pd.DataFrame,
    demand: pd.DataFrame,
    solar: pd.DataFrame,
    temperature: pd.DataFrame,
    year: int,
) -> pd.DataFrame:

    df_combined = [spotprice.copy(), demand.copy(), solar.copy(), temperature.copy()]
    names = ["spotprice", "demand", "solar", "temperature"]
    clean_df_combined = []
    interpolation_summaries = []
    # Zeitzonen, Duplikate & Lücken für alle 4 Quellen identisch bereinigen
    for i, df in enumerate(df_combined):

        # Fehlerwerte durch NaN ersetzen
        df = df.replace([-999, -9999, -1000], pd.NA)

        # Zeitzonen-Management
        if df.index.tz is None:
            df = df.groupby(level=0).mean()
            df.index = df.index.tz_localize(
                "Europe/Berlin", ambiguous="NaT", nonexistent="NaT"
            )
        else:
            df.index = df.index.tz_convert("Europe/Berlin")

        df = df[df.index.year == year]

        # Bereinigung
        df = df[~df.index.isna()]

        # Alle Spalten zwingend in numerische Werte umwandeln
        df = df.apply(pd.to_numeric, errors="coerce")

        # Resampling auf exakt 1 Stunde
        df = df.select_dtypes(include="number").resample("1h").mean()

        # Interpolation (Limit 3)
        for col in df.columns:
            missing_count = df[col].isna().sum()
            if missing_count > 0:
                interpolation_summaries.append(f"{col}({missing_count})")
                df[col] = df[col].interpolate(
                    method="linear", limit=3, limit_direction="both"
                )

        clean_df_combined.append(df)

    # Alle 4 sauberen DataFrames an ihrem DatetimeIndex zusammenfügen
    df = pd.concat(clean_df_combined, axis=1, join="inner")
    df = df.fillna(0.0)

    if interpolation_summaries:
        print(f"interpolated: {', '.join(interpolation_summaries)}")

    return df
