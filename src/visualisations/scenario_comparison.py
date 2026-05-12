import plotly.graph_objects as go
import pandas as pd
import os


def create_scenario_comparison(
    summary_df: pd.DataFrame, out_dir: str = "dashboard_files"
):
    """
    Erstellt ein Bar-Chart zur Darstellung der NPV-Zusammensetzung (Barwerte).
    Kosten stapeln sich ins Negative, Erlöse stapeln sich ab dem tiefsten Kostenpunkt.
    Speichert das Ergebnis als interaktive HTML-Datei.
    """
    os.makedirs(out_dir, exist_ok=True)
    scenarios = summary_df.index.tolist()

    # --- 1. DATEN EXTRAHIEREN ---
    # Diese exakten Keys kommen jetzt aus der neuen kpi_universal.py
    capex = summary_df["CAPEX (EUR)"].values
    opex = summary_df["OPEX (EUR)"].values
    export = summary_df["Export Revenue (EUR)"].values
    saved = summary_df["Saved Import (EUR)"].values
    npv = summary_df["NPV (EUR)"].values

    fig = go.Figure()

    # --- 2. LINKE SÄULE (KOSTEN) ---
    # A. CAPEX (Startet bei 0, geht ins Negative)
    fig.add_trace(
        go.Bar(
            name="Discounted CAPEX",
            x=scenarios,
            y=-capex,  # Höhe (geht nach unten)
            base=0,  # Startpunkt
            marker_color="#de2d26",  # Rot
            offsetgroup=0,  # Gruppe 0 (Links)
            hovertemplate="CAPEX: %{y:,.0f} €<extra></extra>",
        )
    )

    # B. OPEX (Startet am unteren Ende der CAPEX, geht weiter ins Negative)
    fig.add_trace(
        go.Bar(
            name="Discounted OPEX",
            x=scenarios,
            y=-opex,
            base=-capex,  # Startet genau da, wo CAPEX aufhört
            marker_color="#fc9272",  # Helles Rot
            offsetgroup=0,
            hovertemplate="OPEX: %{y:,.0f} €<extra></extra>",
        )
    )

    # --- 3. RECHTE SÄULE (ERLÖSE) ---
    # Tiefster Punkt = -(CAPEX + OPEX)
    bottom_of_costs = -(capex + opex)

    # C. Export Remuneration (Startet am tiefsten Punkt, geht ins Positive)
    fig.add_trace(
        go.Bar(
            name="Discounted Export Revenues",
            x=scenarios,
            y=export,
            base=bottom_of_costs,  # Startet ganz unten am OPEX-Boden!
            marker_color="#31a354",  # Grün
            offsetgroup=1,  # Gruppe 1 (Rechts daneben)
            hovertemplate="Export: +%{y:,.0f} €<extra></extra>",
        )
    )

    # D. Saved Import Costs (Startet auf dem Export-Balken, geht weiter hoch)
    fig.add_trace(
        go.Bar(
            name="Discounted Saved Import Costs",
            x=scenarios,
            y=saved,
            base=bottom_of_costs + export,  # Startet da, wo Export aufhört
            marker_color="#a1d99b",  # Helles Grün
            offsetgroup=1,
            hovertemplate="Saved Import: +%{y:,.0f} €<extra></extra>",
        )
    )

    # --- 4. NPV MARKIERUNG (Mit Text-Label) ---
    fig.add_trace(
        go.Scatter(
            name="Net Present Value (NPV)",
            x=scenarios,
            y=npv,
            mode="markers+text",  # Erweitert um Text-Anzeige
            text=[
                f"<b>{v:,.0f} €</b>".replace(",", ".") for v in npv
            ],  # Formatiert als "1.234 €"
            textposition="top center",  # Platziert den Wert mittig über dem Marker
            textfont=dict(size=12, color="black"),
            marker=dict(color="black", size=25, symbol="line-ew", line_width=4),
            hovertemplate="<b>NPV: %{y:,.0f} €</b><extra></extra>",
        )
    )

    # --- 5. LAYOUT ---
    fig.update_layout(
        title=dict(
            text="NPV and cost structure across the four regulation cases (20 Years)",
            font_size=20,
        ),
        template="plotly_white",
        barmode="group",  # Zwingt Kosten (Gruppe 0) und Erlöse (Gruppe 1) nebeneinander
        height=450,
        margin=dict(l=60, r=40, t=80, b=40),
        yaxis=dict(title="Discounted Cash Flows [EUR]", showgrid=True, zeroline=False),
        hovermode="x unified",
        legend=dict(
            orientation="h",
            yanchor="top",  # Verankert die Legende an ihrer Oberkante
            y=-0.15,  # Schiebt sie ein gutes Stück unter die X-Achse
            xanchor="center",  # Zentriert die Legende
            x=0.5,  # Setzt sie genau in die Mitte
        ),
    )

    # Rote gestrichelte Null-Linie zur Orientierung
    fig.add_hline(y=0, line_dash="dash", line_color="black", line_width=1.5)

    # --- 6. HTML EXPORT ---
    html_chart = fig.to_html(full_html=False, include_plotlyjs=False)

    html_content = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <script src="https://cdn.plot.ly/plotly-2.32.0.min.js"></script>
    <style>
        body {{ font-family: Arial, sans-serif; background-color: white; padding: 20px; }}
        .chart-container {{ 
            border: 1px solid #ddd; 
            padding: 20px; 
            border-radius: 10px; 
            box-shadow: 0 4px 8px rgba(0,0,0,0.1);
            max-width: 1000px;
            margin: auto;
            background: #fff;
        }}
    </style>
</head>
<body>
    <div class="chart-container">
        <h2>5.3 NPV Component Breakdown</h2>
        <p>The following chart illustrates the composition of the Net Present Value (NPV) for each regulation scheme. 
        Discounted capital and operational expenditures stack negatively, while discounted revenues and savings 
        build positively from the minimum cost baseline. The peak of the revenue column aligns exactly with the final NPV.</p>
        {html_chart}
    </div>
</body>
</html>
"""

    outname = os.path.join(out_dir, "Scenario_Comparison.html")
    with open(outname, "w", encoding="utf-8") as f:
        f.write(html_content)
