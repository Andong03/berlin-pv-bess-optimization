import os
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots


def save_battery_analysis(results_dict, summary_df, out_dir="dashboard_files"):
    """
    Erstellt das Batterie-Dashboard mit:
    1. Ø Täglicher SoC & Dauerlinie (Zeile 1)
    2. Detail-Ansicht KW 3 (Zeile 2 - Winter)
    3. Detail-Ansicht KW 22 (Zeile 3 - Sommer)
    """
    os.makedirs(out_dir, exist_ok=True)

    # Automatische Farbpalette und Szenarien-Filter
    palette = ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd", "#8c564b"]
    scenarios = [name for name in results_dict.keys() if name != "hpv"]

    # Referenz-Szenario für den Spotpreis (z.B. "fixed" oder das erste verfügbare)
    ref_scen = "fixed" if "fixed" in results_dict else scenarios[0]

    # Subplots definieren: 3 Zeilen. Zeile 2 und 3 erstrecken sich über beide Spalten (colspan=2)
    fig = make_subplots(
        rows=3,
        cols=2,
        specs=[
            [{"secondary_y": False}, {"secondary_y": False}],
            [{"colspan": 2, "secondary_y": True}, None],
            [{"colspan": 2, "secondary_y": True}, None],
        ],
        subplot_titles=(
            "Ø Täglicher Ladezustand (0-24h)",
            "SoC Dauerlinie (Auslastung)",
            "Detail-Ansicht: Batterieverhalten in KW 3 (Winter)",
            "Detail-Ansicht: Batterieverhalten in KW 22 (Sommer)",
        ),
        vertical_spacing=0.1,
        horizontal_spacing=0.12,
    )

    # ==========================================================================
    # ZEILE 1: Tagesverlauf & Dauerlinie
    # ==========================================================================
    for i, name in enumerate(scenarios):
        df = results_dict[name]
        color = palette[i % len(palette)]
        label = str(name).replace("_", " ").title()

        e_max_opt = (
            summary_df.loc[name, "Opt. Battery (kWh)"]
            if name in summary_df.index
            else 1.0
        )

        if e_max_opt > 0:
            # 1.1 Ø Täglicher SoC
            daily = df.groupby(df.index.hour)["soc"].mean() / e_max_opt * 100
            fig.add_trace(
                go.Scatter(
                    x=daily.index,
                    y=daily.values,
                    mode="lines",
                    name=label,
                    line=dict(color=color, width=3),
                    legendgroup=name,
                    hovertemplate="Stunde: %{x}h<br>SoC: %{y:.1f}%",
                ),
                row=1,
                col=1,
            )

            # 1.2 SoC Dauerlinie
            soc_sorted = np.sort(df["soc"] / e_max_opt * 100)[::-1]
            x_range = np.linspace(0, 100, len(soc_sorted))
            fig.add_trace(
                go.Scatter(
                    x=x_range,
                    y=soc_sorted,
                    mode="lines",
                    name=label,
                    line=dict(color=color, width=2),
                    legendgroup=name,
                    showlegend=False,
                    hovertemplate="Zeitanteil: %{x:.1f}%<br>SoC: %{y:.1f}%",
                ),
                row=1,
                col=2,
            )

    # ==========================================================================
    # ZEILE 2 & 3: Detail-Ansichten (Zoom) für KW 3 und KW 22
    # ==========================================================================
    weeks_to_plot = [(3, 2), (22, 3)]  # (Kalenderwoche, Zeile im Plotly-Grid)

    for week_idx, row_idx in weeks_to_plot:
        # Maske erstellen basierend auf der ISO-Woche
        mask = results_dict[ref_scen].index.isocalendar().week == week_idx

        if mask.sum() > 0:
            # Spotpreis auf der sekundären Y-Achse plotten
            spot_week = results_dict[ref_scen].loc[mask, "spotprice"]
            fig.add_trace(
                go.Scatter(
                    x=spot_week.index,
                    y=spot_week,
                    mode="lines",
                    name="Spotpreis",
                    line=dict(color="gray", width=2, dash="dash"),
                    opacity=0.4,
                    legendgroup="spot",
                    showlegend=(row_idx == 2),  # Nur einmal in der Legende anzeigen
                    hovertemplate="Spotpreis: %{y:.2f} €/MWh<extra></extra>",
                ),
                row=row_idx,
                col=1,
                secondary_y=True,
            )

            # SoC der einzelnen Szenarien für die jeweilige Woche plotten
            for i, name in enumerate(scenarios):
                df = results_dict[name]
                color = palette[i % len(palette)]
                label = str(name).replace("_", " ").title()

                e_max_opt = (
                    summary_df.loc[name, "Opt. Battery (kWh)"]
                    if name in summary_df.index
                    else 1.0
                )
                if e_max_opt > 0:
                    soc_week = df.loc[mask, "soc"] / e_max_opt * 100
                    fig.add_trace(
                        go.Scatter(
                            x=soc_week.index,
                            y=soc_week,
                            mode="lines",
                            name=label,
                            line=dict(color=color, width=2),
                            legendgroup=name,
                            showlegend=False,
                            hovertemplate=f"{label}<br>SoC: %{{y:.1f}}%<extra></extra>",
                        ),
                        row=row_idx,
                        col=1,
                        secondary_y=False,
                    )

    # ==========================================================================
    # LAYOUT & ACHSEN-FORMATIERUNG
    # ==========================================================================
    fig.update_layout(
        template="plotly_white",
        height=1000,  # Höhe erhöht, um 3 Zeilen Platz zu geben
        legend=dict(orientation="h", yanchor="bottom", y=1.03, xanchor="center", x=0.5),
        margin=dict(t=80, b=50, l=50, r=50),
    )

    # Zeile 1: X/Y Achsen
    fig.update_xaxes(
        title_text="Uhrzeit [h]", tickmode="linear", tick0=0, dtick=4, row=1, col=1
    )
    fig.update_yaxes(title_text="SoC [%]", range=[0, 105], row=1, col=1)
    fig.update_xaxes(title_text="Jahresanteil [%]", row=1, col=2)
    fig.update_yaxes(title_text="SoC [%]", range=[0, 105], row=1, col=2)

    # Zeile 2 & 3: X/Y Achsen formatieren
    for r in [2, 3]:
        # X-Achse: Wochentag + Uhrzeit (z.B. Mon 12:00)
        fig.update_xaxes(tickformat="%a %H:%M", tickangle=0, row=r, col=1)
        # Primäre Y-Achse (SoC)
        fig.update_yaxes(
            title_text="SoC [%]", range=[-5, 105], secondary_y=False, row=r, col=1
        )
        # Sekundäre Y-Achse (Spotpreis)
        fig.update_yaxes(
            title_text="Spotpreis [€/MWh]",
            showgrid=False,
            secondary_y=True,
            row=r,
            col=1,
        )

    outname = os.path.join(out_dir, "Battery_Analysis.html")
    fig.write_html(outname)
    print(f"Batterie-Grafiken (inkl. Zoom-Ansichten) gespeichert unter: {outname}")

    return outname
