import plotly.graph_objects as go
import pandas as pd
import os


def create_ssi_payback_table(
    summary_df: pd.DataFrame, out_dir: str = "dashboard_files", baseline_name: str = "A"
):
    """
    Erstellt eine übersichtliche Tabelle mit den wichtigsten KPIs und Delta NPV.
    Szenario A (oder die definierte Baseline) bleibt immer weiß.
    Alle anderen Szenarien werden relativ dazu eingefärbt:
    Besser als A = Grün, Schlechter als A = Rot.
    """
    os.makedirs(out_dir, exist_ok=True)
    scenarios = summary_df.index.tolist()

    # --- 0. Finde den Index von Szenario A ---
    base_idx = 0
    for i, name in enumerate(scenarios):
        if baseline_name in str(name):
            base_idx = i
            break

    def get_relative_color(val, base_val, vmin, vmax, better="high"):
        if val == base_val:
            return "white"  # Die Baseline ist IMMER reinweiß

        is_better = (val > base_val) if better == "high" else (val < base_val)

        if is_better:
            max_better_diff = (
                abs(vmax - base_val) if better == "high" else abs(vmin - base_val)
            )
            norm = abs(val - base_val) / max_better_diff if max_better_diff > 0 else 0

            # Sehr sanftes Pastell-Grün
            r = int(255 - 40 * norm)
            g = int(255 - 5 * norm)
            b = int(255 - 40 * norm)
        else:
            max_worse_diff = (
                abs(vmin - base_val) if better == "high" else abs(vmax - base_val)
            )
            norm = abs(val - base_val) / max_worse_diff if max_worse_diff > 0 else 0

            # Sehr sanftes Pastell-Rot
            r = 255
            g = int(255 - 40 * norm)
            b = int(255 - 40 * norm)

        return f"rgb({r},{g},{b})"

    # --- 2. Rohe Daten extrahieren ---
    ssi_raw = summary_df["Autarky (%)"].values
    npv_raw = summary_df["NPV (EUR)"].values

    payback_raw = []
    for p in summary_df["Payback (years)"]:
        if isinstance(p, str) or p >= 20:
            payback_raw.append(21.0)  # Strafe für keine Amortisation
        else:
            payback_raw.append(float(p))

    # --- NEU: Delta NPV berechnen ---
    npv_base = npv_raw[base_idx]
    delta_npv_raw = [v - npv_base for v in npv_raw]

    # --- 3. Formatierte Strings für die Anzeige ---
    ssi_values = [f"{v:.1f} %" for v in ssi_raw]
    npv_values = [f"{v:,.0f} €".replace(",", ".") for v in npv_raw]
    payback_values = ["> 20 a" if p >= 20 else f"{p:.1f} a" for p in payback_raw]

    # Delta NPV formatieren (mit Vorzeichen)
    delta_npv_values = []
    for val in delta_npv_raw:
        if val > 0:
            delta_npv_values.append(f"+{val:,.0f} €".replace(",", "."))
        elif val < 0:
            delta_npv_values.append(f"{val:,.0f} €".replace(",", "."))
        else:
            delta_npv_values.append("0 €")

    # --- 4. Farben pro Spalte relativ zu "A" berechnen ---
    col_colors = []
    col_colors.append(["white"] * len(scenarios))  # Spalte 1: Namen bleiben weiß

    # Spalte 2: SSI (Höher = besser)
    ssi_min, ssi_max = min(ssi_raw), max(ssi_raw)
    ssi_base = ssi_raw[base_idx]
    col_colors.append(
        [
            get_relative_color(v, ssi_base, ssi_min, ssi_max, better="high")
            for v in ssi_raw
        ]
    )

    # Spalte 3: Amortisation (Niedriger = besser)
    pay_min, pay_max = min(payback_raw), max(payback_raw)
    pay_base = payback_raw[base_idx]
    col_colors.append(
        [
            get_relative_color(v, pay_base, pay_min, pay_max, better="low")
            for v in payback_raw
        ]
    )

    # Spalte 4 & 5: NPV & Delta NPV (Höher = besser)
    # Da Delta NPV exakt proportional zum NPV ist, können wir dieselbe Farbmatrix für beide Spalten nutzen!
    npv_min, npv_max = min(npv_raw), max(npv_raw)
    npv_colors = [
        get_relative_color(v, npv_base, npv_min, npv_max, better="high")
        for v in npv_raw
    ]
    col_colors.append(npv_colors)  # Farbe für NPV
    col_colors.append(npv_colors)  # Farbe für Delta NPV

    # --- 5. Plotly Tabelle erstellen ---
    fig = go.Figure(
        data=[
            go.Table(
                header=dict(
                    values=[
                        "<b>Regulation Scheme (Scenario)</b>",
                        "<b>Self-Sufficiency (SSI)</b>",
                        "<b>Amortization Time</b>",
                        "<b>Net Present Value</b>",
                        "<b>Delta NPV</b>",  # <--- NEUE SPALTE
                    ],
                    fill_color="#f0f2f6",
                    line_color="#dee2e6",
                    align="center",
                    font=dict(size=14, color="#333"),
                ),
                cells=dict(
                    values=[
                        scenarios,
                        ssi_values,
                        payback_values,
                        npv_values,
                        delta_npv_values,
                    ],  # <--- NEUE DATEN
                    fill_color=col_colors,
                    line_color="#dee2e6",
                    align="center",
                    font=dict(size=13, color="black"),
                    height=35,
                ),
            )
        ]
    )

    fig.update_layout(
        title=dict(
            text="Summary of Key Performance Indicators (Benchmarked to Scenario A)",
            font_size=20,
        ),
        margin=dict(l=20, r=20, t=60, b=20),
        height=300,
    )

    # --- 6. HTML EXPORT ---
    html_chart = fig.to_html(full_html=False, include_plotlyjs="cdn")

    html_content = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <script src="https://cdn.plot.ly/plotly-2.32.0.min.js"></script>
    <style>
        body {{ font-family: Arial, sans-serif; background-color: white; padding: 20px; }}
        .table-container {{ 
            border: 1px solid #ddd; 
            padding: 20px; 
            border-radius: 10px; 
            box-shadow: 0 4px 8px rgba(0,0,0,0.1);
            max-width: 900px;
            margin: auto;
            background: #fff;
        }}
    </style>
</head>
<body>
    <div class="table-container">
        <h2>5.4 Key Performance Indicators (KPI) Summary</h2>
        <p>Table X provides a comprehensive summary of the technical and economic performance metrics. 
        A relative color scale is applied column-wise, benchmarking all configurations against <strong>Scenario A</strong> (white). 
        Green cells indicate an improvement over Scenario A, while red cells indicate a deterioration.</p>
        {html_chart}
    </div>
</body>
</html>
"""

    outname = os.path.join(out_dir, "SSI_Payback_Table.html")
    with open(outname, "w", encoding="utf-8") as f:
        f.write(html_content)
