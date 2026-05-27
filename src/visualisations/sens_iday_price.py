import os
import pandas as pd
import plotly.graph_objects as go

# Die Sensitivitäts-Funktion wird direkt aus dem src-Verzeichnis importiert
from price_sensitivity import apply_price_sensitivity


def create_sensitivity_comparison_dashboard(
    df: pd.DataFrame, cfg: dict, out_dir: str = "dashboard_files"
):
    """
    Erstellt ein interaktives HTML-Dashboard, das zwei Graphen (dp und alpha Sensitivität)
    nebeneinander anzeigt. Das Layout orientiert sich am Intraday-Profil.
    """
    os.makedirs(out_dir, exist_ok=True)

    # Basis-Strompreis aus der Konfiguration laden
    power_price = cfg.get("power_price_eur_per_kwh", 0.37)

    # --- 1. Sensitivitäten anwenden und in EUR/MWh umrechnen ---
    p_base = df["spotprice"] * 1000

    # DP Szenarien (Level): Down (-0.05) und Up (+0.10) basierend auf config.py Ranges
    p_dp_down_kw, _ = apply_price_sensitivity(
        df, cfg, {"dp": -0.05, "alpha": 1.0, "gamma": 0.0}, power_price
    )
    p_dp_up_kw, _ = apply_price_sensitivity(
        df, cfg, {"dp": 0.10, "alpha": 1.0, "gamma": 0.0}, power_price
    )
    p_dp_down = p_dp_down_kw * 1000
    p_dp_up = p_dp_up_kw * 1000

    # Alpha Szenarien (Volatility): Down (0.5) und Up (2.0) basierend auf config.py Ranges
    p_alpha_down_kw, _ = apply_price_sensitivity(
        df, cfg, {"dp": 0.0, "alpha": 0.5, "gamma": 0.0}, power_price
    )
    p_alpha_up_kw, _ = apply_price_sensitivity(
        df, cfg, {"dp": 0.0, "alpha": 2.0, "gamma": 0.0}, power_price
    )
    p_alpha_down = p_alpha_down_kw * 1000
    p_alpha_up = p_alpha_up_kw * 1000

    # --- 2. Intraday Profile (stündliche Durchschnitte) berechnen ---
    hourly_base = pd.Series(p_base).groupby(df.index.hour).mean()

    hourly_dp_down = pd.Series(p_dp_down).groupby(df.index.hour).mean()
    hourly_dp_up = pd.Series(p_dp_up).groupby(df.index.hour).mean()

    hourly_alpha_down = pd.Series(p_alpha_down).groupby(df.index.hour).mean()
    hourly_alpha_up = pd.Series(p_alpha_up).groupby(df.index.hour).mean()

    # --- 3. Hilfsfunktion für den Graphen-Aufbau ---
    def create_intraday_fig(h_base, h_down, h_up, title, name_down, name_up):
        fig = go.Figure()

        # Linie: Veränderung nach unten (Grün, gestrichelt)
        fig.add_trace(
            go.Scatter(
                x=h_down.index,
                y=h_down,
                mode="lines",
                name=name_down,
                line=dict(color="#2ca25f", width=2, dash="dash"),
            )
        )

        # Linie: Veränderung nach oben (Rot, gestrichelt)
        fig.add_trace(
            go.Scatter(
                x=h_up.index,
                y=h_up,
                mode="lines",
                name=name_up,
                line=dict(color="#de2d26", width=2, dash="dash"),
            )
        )

        # Base Linie (Lila, im Vordergrund gezeichnet für bessere Sichtbarkeit)
        fig.add_trace(
            go.Scatter(
                x=h_base.index,
                y=h_base,
                mode="lines+markers",
                name="Base Spot Price",
                line=dict(color="#756bb1", width=3),
            )
        )

        fig.update_layout(
            title=title,
            template="plotly_white",
            height=300,
            width=500,
            xaxis_title="Hour of the Day (0-23)",
            xaxis=dict(tickmode="linear", tick0=0, dtick=1, range=[-0.5, 23.5]),
            yaxis_title="Spot Price [EUR/MWh]",
            # 1. Unteren Rand (b) erhöhen, damit Platz für die Legende ist
            margin=dict(l=20, r=20, t=50, b=100),
            hovermode="x unified",
            # 2. Legende nach unten positionieren
            legend=dict(
                orientation="h",  # Horizontal bleibt
                yanchor="top",  # Ankerpunkt der Legende ist oben
                y=-0.25,  # Position unterhalb der x-Achse (0 ist die Achse)
                xanchor="center",  # Mittig ausrichten
                x=0.5,  # Horizontale Mitte
            ),
        )
        fig.update_yaxes(showgrid=True)
        return fig

    # --- 4. Graphen generieren ---
    fig_dp = create_intraday_fig(
        hourly_base,
        hourly_dp_down,
        hourly_dp_up,
        "Intraday Profile: Price Level Shift (dp)",
        "dp = -50 EUR/kWh",
        "dp = +100 EUR/kWh",
    )

    fig_alpha = create_intraday_fig(
        hourly_base,
        hourly_alpha_down,
        hourly_alpha_up,
        "Intraday Profile: Price Volatility (alpha)",
        "alpha = 0.5 (50%)",
        "alpha = 2.0 (200%)",
    )

    # --- 5. HTML Struktur zusammenbauen ---
    html_dp = fig_dp.to_html(full_html=False, include_plotlyjs=False)
    html_alpha = fig_alpha.to_html(full_html=False, include_plotlyjs=False)

    html_content = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<script src="https://cdn.plot.ly/plotly-2.32.0.min.js"></script>
<style>
    body {{ font-family: Arial, sans-serif; background-color: white; padding: 20px; margin: 0; box-sizing: border-box; }}
    h2 {{ color: #333; margin-bottom: 20px; }}
    /* CSS Flexbox um die Graphen nebeneinander zu setzen */
    .flex-container {{ display: flex; flex-wrap: wrap; gap: 20px; margin-bottom: 40px; }}
    .graph-container {{ flex: 1; min-width: 450px; border: 1px solid #ddd; padding: 10px; border-radius: 5px; box-shadow: 2px 2px 5px rgba(0,0,0,0.05); }}
</style>
</head>
<body>

    <h2>Sensitivity Analysis: Price Level vs. Volatility</h2>
    
    <div class="flex-container">
        <div class="graph-container">
            {html_dp}
        </div>
        <div class="graph-container">
            {html_alpha}
        </div>
    </div>

</body>
</html>
"""

    # --- 6. Speichern ---
    outname = os.path.join(out_dir, "Sensitivity_Comparison.html")
    with open(outname, "w", encoding="utf-8") as f:
        f.write(html_content)

    return outname
