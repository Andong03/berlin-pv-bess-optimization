import os
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots


def create_random_graphs(df_all: pd.DataFrame, config: dict, out_dir="dashboard_files"):
    """
    Erstellt ein interaktives Plotly-Dashboard und speichert es als HTML.
    Die 4. Spalte (Tabellen) wurde entfernt, da diese separat ausgelagert wurden.
    (kpi_dict wird als Parameter beibehalten, damit der Aufruf in der main.py nicht bricht)
    """

    df = df_all.copy()

    # 0. Datenvorbereitung
    if not isinstance(df.index, pd.DatetimeIndex):
        df.index = pd.to_datetime(df.index)

    fixed_grid_price = config.get("power_price_eur_per_kwh", 0.40)
    eeg_price = config.get("eeg_fit_eur_per_kwh", 0.08)

    # Berechnung Self-Consumption falls nicht vorhanden
    if "self_consumption" not in df.columns:
        df["self_consumption"] = np.minimum(df["generation"], df["demand"])

    # 1. Figure Setup (2 Zeilen, 3 Spalten)
    # Zeile 2, Spalte 3 bleibt leer (None)
    fig = make_subplots(
        rows=2,
        cols=3,
        specs=[
            [{"secondary_y": False}, {"secondary_y": False}, {"secondary_y": False}],
            [{"secondary_y": True}, {"secondary_y": False}, None],
        ],
        subplot_titles=(
            "Kalenderwoche 3",
            "Kalenderwoche 22",
            "Kalenderwoche 45",
            "Monatlicher Ertrag & Ersparnis",
            "Stunden Spotpreis < EEG",
            "",
        ),
        vertical_spacing=0.15,
        horizontal_spacing=0.08,
    )

    hardware_case = config.get("hardware_case", "H")
    scenario_name = config.get("scenario", config.get("scenario_name", "Scenario"))

    # ==========================================================================
    # ZEILE 1 (Spalten 1-3): Kalenderwochen Plots
    # ==========================================================================
    weeks_to_plot = [3, 22, 45]

    for i, week in enumerate(weeks_to_plot):
        col = i + 1
        mask = df.index.isocalendar().week == week
        df_week = df[mask]

        if not df_week.empty:
            # Demand (Fläche)
            fig.add_trace(
                go.Scatter(
                    x=df_week.index,
                    y=df_week["demand"],
                    mode="lines",
                    line=dict(color="#2c3e50", width=1.5),
                    fill="tozeroy",
                    fillcolor="rgba(44, 62, 80, 0.2)",
                    name="Last",
                    showlegend=(i == 0),
                    legendgroup="demand",
                    hovertemplate="%{x|%a %H:%M}<br>Last: %{y:.2f} kW<extra></extra>",
                ),
                row=1,
                col=col,
            )

            # PV Generation (Fläche)
            fig.add_trace(
                go.Scatter(
                    x=df_week.index,
                    y=df_week["generation"],
                    mode="lines",
                    line=dict(color="#f1c40f", width=1.5),
                    fill="tozeroy",
                    fillcolor="rgba(241, 196, 15, 0.4)",
                    name="PV",
                    showlegend=(i == 0),
                    legendgroup="pv",
                    hovertemplate="%{x|%a %H:%M}<br>PV: %{y:.2f} kW<extra></extra>",
                ),
                row=1,
                col=col,
            )

            # X-Achse Formatierung (Wochentag + Uhrzeit)
            fig.update_xaxes(tickformat="%a %H:%M", row=1, col=col)

            # Y-Achse Label nur beim ersten Plot
            if i == 0:
                fig.update_yaxes(title_text="Leistung [kW]", row=1, col=col)

    # ==========================================================================
    # ZEILE 2 (Spalte 1): Monatliche PV + Ersparnis
    # ==========================================================================
    df_monthly = df.resample("ME").sum()
    months_labels = [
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

    # Sicherstellen, dass die Monate exakt zu den Daten passen
    actual_months = [months_labels[m - 1] for m in df_monthly.index.month]

    monthly_self_cons_kwh = df["self_consumption"].resample("ME").sum()
    monthly_savings_eur = monthly_self_cons_kwh * fixed_grid_price

    # PV Erzeugung (Balkendiagramm)
    fig.add_trace(
        go.Bar(
            x=actual_months,
            y=df_monthly["generation"],
            name="PV Erzeugung",
            marker_color="#f39c12",
            opacity=0.7,
            hovertemplate="%{x}: %{y:.0f} kWh<extra></extra>",
        ),
        row=2,
        col=1,
        secondary_y=False,
    )

    # Ersparnis (Liniendiagramm auf der rechten Y-Achse)
    fig.add_trace(
        go.Scatter(
            x=actual_months,
            y=monthly_savings_eur,
            name="Ersparnis",
            mode="lines+markers",
            line=dict(color="#27ae60", width=2.5),
            hovertemplate="%{x}: %{y:.0f} €<extra></extra>",
        ),
        row=2,
        col=1,
        secondary_y=True,
    )

    fig.update_yaxes(title_text="Erzeugung [kWh]", secondary_y=False, row=2, col=1)
    fig.update_yaxes(title_text="Gesparte Kosten [€]", secondary_y=True, row=2, col=1)

    # ==========================================================================
    # ZEILE 2 (Spalte 2): Stunden Spotpreis < EEG
    # ==========================================================================
    if "spotprice" in df.columns:
        hours_below_eeg = (df["spotprice"] < eeg_price).resample("ME").sum()

        fig.add_trace(
            go.Bar(
                x=actual_months,
                y=hours_below_eeg,
                name="Stunden < EEG",
                marker_color="#c0392b",
                opacity=0.7,
                hovertemplate="%{x}: %{y} h<extra></extra>",
            ),
            row=2,
            col=2,
        )

        fig.update_yaxes(title_text="Anzahl Stunden", row=2, col=2)

    # ==========================================================================
    # Layout Adjustment & Speichern
    # ==========================================================================
    fig.update_layout(
        title_text=f"Overview: {hardware_case} | {scenario_name}",
        template="plotly_white",
        height=800,
        hovermode="x unified",
        legend=dict(orientation="h", yanchor="bottom", y=1.05, xanchor="center", x=0.5),
        margin=dict(t=100, b=50, l=50, r=50),
    )

    # HTML Speicherung
    os.makedirs(out_dir, exist_ok=True)

    def _safe(s: str) -> str:
        s = str(s)
        for ch in [" ", "/", "\\", ":", ";", ",", "|"]:
            s = s.replace(ch, "_")
        return s

    fname = "random_graphen.html"
    outpath = os.path.join(out_dir, fname)

    fig.write_html(outpath)

    return outpath
