import os
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots


def create_monthly_energy_balance(results_dict, df_h, out_dir="dashboard_files"):
    """
    Erstellt ein 3x3 Raster mit den monatlichen Summen.
    Nutzt den Basis-DataFrame df_h (mit Spalten 'Demand', 'Gen') für H und H-PV.
    """
    os.makedirs(out_dir, exist_ok=True)
    months = [
        "Jan",
        "Feb",
        "Mär",
        "Apr",
        "Mai",
        "Jun",
        "Jul",
        "Aug",
        "Sep",
        "Okt",
        "Nov",
        "Dez",
    ]

    # 1. Basis-Zeitreihen aus dem DataFrame extrahieren
    s_demand = df_h["demand"]
    s_gen = df_h["generation"]

    # 2. Hilfsfunktion für Monatssummen
    def get_monthly(series):
        if series is not None and not series.empty:
            # Falls der Index kein Datetime-Index ist, bauen wir uns einen für das Jahr
            if not hasattr(series.index, "month"):
                dummy_idx = pd.date_range(
                    start="2026-01-01", periods=len(series), freq="h"
                )
                series.index = dummy_idx

            monthly = series.groupby(series.index.month).sum()
            return [monthly.get(m, 0.0) for m in range(1, 13)]
        return [0.0] * 12

    # 3. DATEN FÜR DIE 3 SZENARIEN BERECHNEN

    # Szenario 1: H (Nur Haushalt)
    h_import = get_monthly(s_demand)
    h_export = [0.0] * 12
    h_storage = [0.0] * 12

    # Szenario 2: H-PV (Haushalt + PV)
    # .fillna(0) fängt Lücken ab, .clip(lower=0) verhindert negative Werte
    hpv_import_series = (s_demand - s_gen).fillna(0).clip(lower=0)
    hpv_export_series = (s_gen - s_demand).fillna(0).clip(lower=0)

    hpv_import = get_monthly(hpv_import_series)
    hpv_export = get_monthly(hpv_export_series)
    hpv_storage = [0.0] * 12

    # Szenario 3: H-PV-B (Haushalt + PV + Batterie)
    # Wir nehmen "A_Fixed_Reference" als Referenz-Batterieszenario (oder das erste verfügbare)
    hpvb_key = (
        "A_Fixed_Reference"
        if "A_Fixed_Reference" in results_dict
        else list(results_dict.keys())[0]
    )
    df_hpvb = results_dict[hpvb_key]

    hpvb_import = get_monthly(df_hpvb["grid_import"])
    hpvb_export = get_monthly(df_hpvb["grid_export"])
    hpvb_storage = get_monthly(df_hpvb["batt_charge"])

    plot_data = [
        {
            "name": "Haushalt (H)",
            "import": h_import,
            "export": h_export,
            "storage": h_storage,
        },
        {
            "name": "Haushalt + PV (H-PV)",
            "import": hpv_import,
            "export": hpv_export,
            "storage": hpv_storage,
        },
        {
            "name": "H-PV + Batterie (H-PV-B)",
            "import": hpvb_import,
            "export": hpvb_export,
            "storage": hpvb_storage,
        },
    ]

    # 4. MAXIMA BERECHNEN FÜR EINHEITLICHE ACHSEN
    max_import = max([max(d["import"]) for d in plot_data]) * 1.1
    max_export = max([max(d["export"]) for d in plot_data]) * 1.1
    max_storage = max([max(d["storage"]) for d in plot_data]) * 1.1

    # Fallbacks für Nullen
    if max_import == 0:
        max_import = 100
    if max_export == 0:
        max_export = 100
    if max_storage == 0:
        max_storage = 100

    # 5. SUBPLOTS ERSTELLEN
    titles = []
    for p in plot_data:
        titles.extend(
            [
                f"Import | {p['name']}",
                f"Export | {p['name']}",
                f"Speicherladung | {p['name']}",
            ]
        )

    fig = make_subplots(
        rows=3,
        cols=3,
        subplot_titles=titles,
        vertical_spacing=0.1,
        horizontal_spacing=0.08,
    )

    colors = ["#EF553B", "#00CC96", "#FECB52"]  # Rot, Grün, Gelb

    # 6. PLOTTING
    for i, data in enumerate(plot_data):
        row = i + 1

        # Import
        fig.add_trace(
            go.Bar(
                x=months,
                y=data["import"],
                marker_color=colors[0],
                hovertemplate="%{x}: %{y:.1f} kWh<extra></extra>",
            ),
            row=row,
            col=1,
        )

        # Export
        fig.add_trace(
            go.Bar(
                x=months,
                y=data["export"],
                marker_color=colors[1],
                hovertemplate="%{x}: %{y:.1f} kWh<extra></extra>",
            ),
            row=row,
            col=2,
        )

        # Speicher
        fig.add_trace(
            go.Bar(
                x=months,
                y=data["storage"],
                marker_color=colors[2],
                hovertemplate="%{x}: %{y:.1f} kWh<extra></extra>",
            ),
            row=row,
            col=3,
        )

    # 7. LAYOUT & SKALIERUNG
    fig.update_layout(
        title_text="Monatliche Energiebilanz im Systemvergleich",
        height=900,
        showlegend=False,
        template="plotly_white",
        margin=dict(t=100, b=50, l=50, r=50),
    )

    # Gleichschaltung der Y-Achsen
    for r in range(1, 4):
        fig.update_yaxes(
            range=[0, max_import],
            title_text="Energie [kWh]" if r == 2 else "",
            row=r,
            col=1,
        )
        fig.update_yaxes(range=[0, max_export], row=r, col=2)
        fig.update_yaxes(range=[0, max_storage], row=r, col=3)

    outname = os.path.join(out_dir, "Monthly_Energy_Balance.html")
    fig.write_html(outname)

    return outname
