# src/visualisations/baseline_2025.py

import os
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots


def create_baseline_2025(df: pd.DataFrame, out_dir: str = "dashboard_files"):
    """
    Berechnet Metriken und erstellt interaktive Plotly-Graphen für die Baseline 2025.
    Speichert das Ergebnis als 'Baseline_2025.html' im angegebenen Verzeichnis.
    """
    os.makedirs(out_dir, exist_ok=True)

    # --- 1. Datenvorbereitung & Metriken ---
    price_mwh = df["spotprice"] * 1000
    ghi = df["global_irr"]
    temp = df["temperature"]

    neg_price_hours = (price_mwh < 0).sum()
    std_price = price_mwh.std()
    avg_price = price_mwh.mean()

    capture_price = (price_mwh * ghi).sum() / ghi.sum()
    capture_rate = (capture_price / avg_price) * 100
    corr_ghi_price = ghi.corr(price_mwh)

    max_temp = temp.max()
    max_temp_date = temp.idxmax()
    total_ghi_kwh = ghi.sum() / 1000

    metrics = [
        ("Negative Price Hours", f"{neg_price_hours} h"),
        ("Average Spot Price", f"{avg_price:.2f} &euro;/MWh"),
        ("Average Capture Price", f"{capture_price:.2f} &euro;/MWh"),
        ("Market Value Factor (Capture Rate)", f"{capture_rate:.1f} %"),
        ("Spot Price Volatility (Std Dev)", f"{std_price:.2f} &euro;/MWh"),
        ("Correlation (GHI vs. Spot Price)", f"{corr_ghi_price:.3f}"),
        ("Maximum Temperature", f"{max_temp:.1f} &deg;C"),
        ("Time of Max Temperature", max_temp_date.strftime("%d.%m.%Y %H:%M")),
        ("Total Annual GHI", f"{total_ghi_kwh:,.0f} kWh/m&sup2;".replace(",", ".")),
    ]

    # --- 2. Interaktive Graphen (Plotly) erstellen ---

    # Template für sauberes Dashboard-Design
    layout_template = "plotly_white"

    # --- Graph 1: Monthly Market Characteristics & Generation ---
    monthly_avg_price = price_mwh.groupby(df.index.month).mean()
    monthly_capture_price = (price_mwh * ghi).groupby(
        df.index.month
    ).sum() / ghi.groupby(df.index.month).sum()
    monthly_capture_rate = (monthly_capture_price / monthly_avg_price) * 100
    monthly_solar_gen = df["generation"].groupby(df.index.month).sum()
    monthly_neg_prices = (price_mwh < 0).groupby(df.index.month).sum()

    months = [
        "Jan",
        "Feb",
        "Mar",
        "Apr",
        "May",
        "Jun",
        "Jul",
        "Aug",
        "Sep",
        "Oct",
        "Nov",
        "Dec",
    ]

    fig1 = make_subplots(specs=[[{"secondary_y": True}]])

    # 1. Solar Generation -> PRIMÄRE ACHSE (wird zuerst/unten gezeichnet)
    fig1.add_trace(
        go.Bar(
            x=months,
            y=monthly_solar_gen,
            name="Solar Generation",
            marker_color="#ffeda0",
            marker_line_color="#feb24c",
            opacity=0.5,
            width=0.6,
        ),
        secondary_y=False,  # Primary = Background layer
    )

    # 2. Negative Preise -> SEKUNDÄRE ACHSE (liegt über der primären)
    fig1.add_trace(
        go.Bar(
            x=months,
            y=monthly_neg_prices,
            name="Negative Price Hours",
            marker_color="#de2d26",
            opacity=0.8,
            width=0.25,
        ),
        secondary_y=False,  # Secondary = Foreground layer
    )

    # 3. Avg Spot Price -> SEKUNDÄRE ACHSE
    fig1.add_trace(
        go.Scatter(
            x=months,
            y=monthly_avg_price,
            name="Avg Spot Price",
            mode="lines+markers",
            line=dict(color="#756bb1", width=3),
        ),
        secondary_y=True,
    )

    # 4. Capture Rate -> SEKUNDÄRE ACHSE
    fig1.add_trace(
        go.Scatter(
            x=months,
            y=monthly_capture_rate,
            name="Capture Rate",
            mode="lines+markers",
            line=dict(color="#de2d26", width=2, dash="dot"),
        ),
        secondary_y=True,
    )

    fig1.update_layout(
        title="Monthly Market Characteristics & Generation 2025",
        template="plotly_white",
        barmode="overlay",
        height=450,
        margin=dict(l=20, r=20, t=50, b=20),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        hovermode="x unified",
    )

    # RECHTE ACHSE: Solar Generation (Primäre Achse im Hintergrund)
    fig1.update_yaxes(
        title_text="Solar Generation [kWh] / Negative Price Hours [h]",
        secondary_y=False,
        side="right",  # Wir schieben die Hintergrund-Achse nach rechts
        range=[0, 2200],
        dtick=400,
        showgrid=True,  # Das Gitter kommt vom Hintergrund
    )

    # LINKE ACHSE: Marktmetriken & Stunden (Sekundäre Achse im Vordergrund)
    fig1.update_yaxes(
        title_text="Avg Spot Price [EUR/MWh] / Capture Rate [%]",
        secondary_y=True,
        side="left",  # Wir schieben die Vordergrund-Achse nach links
        range=[0, 137.5],
        dtick=25,
        showgrid=True,  # Kein zweites Gitter, damit es sauber aussieht
        # tickmode="sync",  # Synchronisiert die Ticks mit der rechten Achse
    )

    # GRAPH 2: Intraday Spot Price Profile + Average Demand
    hourly_avg_price = price_mwh.groupby(df.index.hour).mean()
    hourly_avg_demand = (
        df["demand"].groupby(df.index.hour).mean()
    )  # Nutzt die 'demand' Spalte

    fig2 = make_subplots(specs=[[{"secondary_y": True}]])

    # Preis-Kurve (Primäre Achse)
    fig2.add_trace(
        go.Scatter(
            x=hourly_avg_price.index,
            y=hourly_avg_price,
            mode="lines+markers",
            name="Avg Spot Price",
            line=dict(color="#756bb1", width=3),
        ),
        secondary_y=False,
    )

    # Nachfrage-Kurve (Sekundäre Achse)
    fig2.add_trace(
        go.Scatter(
            x=hourly_avg_demand.index,
            y=hourly_avg_demand,
            mode="lines",
            name="Avg Demand",
            line=dict(color="#636363", width=2, dash="solid"),
            fill="tozeroy",
        ),
        secondary_y=True,
    )

    # Synchronisation der Gitterlinien
    # Wir setzen 'nticks' auf den gleichen Wert für beide Achsen
    num_ticks = 8

    fig2.update_layout(
        title="Average Intraday Profile: Spot Price vs. Demand (2025)",
        template=layout_template,
        height=450,
        xaxis_title="Hour of the Day (0-23)",
        xaxis=dict(tickmode="linear", tick0=0, dtick=1, range=[-0.5, 23.5]),
        margin=dict(l=20, r=20, t=50, b=20),
        hovermode="x unified",
    )

    # Primäre Y-Achse (Preis)
    fig2.update_yaxes(
        title_text="Spot Price [EUR/MWh]",
        secondary_y=False,
        nticks=num_ticks,
        showgrid=True,  # Das Hauptgitter kommt von hier
        range=[0, 140],
    )

    # Sekundäre Y-Achse (Demand)
    # Sekundäre Y-Achse (Demand)
    fig2.update_yaxes(
        title_text="Demand [kWh]",
        secondary_y=True,
        range=[0, 1.4],  # Zwingt die Achse, bis 1.4 zu gehen
        dtick=0.4,  # Setzt die Abstände fest auf 0.2 (0, 0.2, 0.4 ... 1.4)
        showgrid=False,  # Schaltet das rechte Gitter aus, da es sich nun exakt mit links deckt
    )

    # Graph 3: Summer Week (Merit-Order)
    df_week = df.loc["2025-06-16":"2025-06-22"]
    fig3 = make_subplots(specs=[[{"secondary_y": True}]])
    fig3.add_trace(
        go.Scatter(
            x=df_week.index,
            y=df_week["generation"],
            fill="tozeroy",
            name="Solar generation",
            line=dict(color="#feb24c"),
            fillcolor="#ffeda0",
            opacity=0.5,
        ),
        secondary_y=False,
    )
    fig3.add_trace(
        go.Scatter(
            x=df_week.index,
            y=df_week["spotprice"] * 1000,
            name="Spot Price",
            mode="lines+markers",
            line=dict(color="#756bb1", width=3),
        ),
        secondary_y=True,
    )

    fig3.update_layout(
        title="Example Week 22: Merit-Order Effect (16.06. - 22.06.)",
        template=layout_template,
        height=400,
        hovermode="x unified",
        margin=dict(l=20, r=20, t=50, b=20),
    )
    fig3.update_yaxes(title_text="Solar generation [kWh]", secondary_y=False)
    fig3.update_yaxes(title_text="Spot Price [EUR/MWh]", secondary_y=True)
    fig3.add_hline(y=0, line_dash="dash", line_color="red", secondary_y=True)

    # Graph 4: Annual Weather
    daily_ghi = ghi.resample("D").sum() / 1000
    daily_temp_max = temp.resample("D").max()
    temp_smooth = daily_temp_max.rolling(window=7, center=True).mean()

    fig4 = make_subplots(specs=[[{"secondary_y": True}]])
    fig4.add_trace(
        go.Bar(
            x=daily_ghi.index,
            y=daily_ghi,
            name="Daily GHI",
            marker_color="#ffeda0",
            marker_line_color="#feb24c",
            opacity=0.8,
        ),
        secondary_y=False,
    )
    fig4.add_trace(
        go.Scatter(
            x=daily_temp_max.index,
            y=daily_temp_max,
            name="Max Temp",
            line=dict(color="#2ca25f"),
            opacity=0.3,
        ),
        secondary_y=True,
    )
    fig4.add_trace(
        go.Scatter(
            x=temp_smooth.index,
            y=temp_smooth,
            name="7-Day Avg Temp",
            line=dict(color="#006d2c", width=2),
        ),
        secondary_y=True,
    )

    fig4.update_layout(
        title="Meteorological Year 2025 Overview",
        template=layout_template,
        height=400,
        hovermode="x unified",
        margin=dict(l=20, r=20, t=50, b=20),
    )
    fig4.update_yaxes(title_text="Daily GHI [kWh/m²]", secondary_y=False)
    fig4.update_yaxes(title_text="Temperature [°C]", secondary_y=True)

    # --- 3. HTML Extraktion ---
    # include_plotlyjs=False verhindert, dass das Skript 4x geladen wird. Wir binden es 1x im <head> ein.
    html_g1 = fig1.to_html(full_html=False, include_plotlyjs=False)
    html_g2 = fig2.to_html(full_html=False, include_plotlyjs=False)
    html_g3 = fig3.to_html(full_html=False, include_plotlyjs=False)
    html_g4 = fig4.to_html(full_html=False, include_plotlyjs=False)

    # --- 4. HTML Zusammenbau ---
    html_content = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<script src="https://cdn.plot.ly/plotly-2.32.0.min.js"></script>
<style>
    body {{ font-family: Arial, sans-serif; background-color: white; padding: 20px; margin: 0; box-sizing: border-box; }}
    table {{ border-collapse: collapse; width: 100%; max-width: 800px; color: black; font-size: 14px; margin-bottom: 40px; }}
    th, td {{ border: 1px solid black; padding: 8px 12px; }}
    .bg-blue {{ background-color: #d1eaf5; }}
    .text-left {{ text-align: left; }}
    .text-center {{ text-align: center; }}
    .font-bold {{ font-weight: bold; }}
    .font-normal {{ font-weight: normal; }}
    h2, h3 {{ color: #333; }}
    .graph-container {{ margin-bottom: 40px; border: 1px solid #ddd; padding: 10px; border-radius: 5px; box-shadow: 2px 2px 5px rgba(0,0,0,0.05); }}
</style>
</head>
<body>

    <h2>5.1.1 Characteristics of the prices and meteorological inputs in 2025</h2>
    
    <table>
        <thead>
            <tr>
                <th class="bg-blue font-bold text-left">Parameter</th>
                <th class="bg-blue font-bold text-center">Value (2025 Baseline)</th>
            </tr>
        </thead>
        <tbody>
"""
    # Tabellenzeilen einfügen
    for label, val in metrics:
        is_bold = "font-bold" if "Market Value Factor" in label else "font-normal"
        html_content += f"""            <tr>
                <td class="text-left {is_bold}">{label}</td>
                <td class="text-center {is_bold}">{val}</td>
            </tr>
"""

    html_content += f"""        </tbody>
    </table>

    <h3>Visual Analysis</h3>
    
    <div class="graph-container">
        {html_g1}
    </div>
    <div class="graph-container">
        {html_g2}
    </div>
    <div class="graph-container">
        {html_g3}
    </div>
    <div class="graph-container">
        {html_g4}
    </div>

</body>
</html>
"""

    # --- 5. Speichern ---
    outname = os.path.join(out_dir, "Baseline_2025.html")
    with open(outname, "w", encoding="utf-8") as f:
        f.write(html_content)
