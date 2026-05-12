import plotly.graph_objects as go
import pandas as pd
import os


def create_market_subsidy_table(
    summary_df: pd.DataFrame, out_dir: str = "dashboard_files", baseline_name: str = "A"
):
    """
    Erstellt eine übersichtliche Tabelle für Marktwert, Curtailment und Subventionskosten.
    Szenario A (oder die definierte Baseline) bleibt immer weiß.
    Grün = Besser als A (Höherer Marktwert, niedrigeres Curtailment, niedrigere Subventionen).
    Rot = Schlechter als A.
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
    mvf_raw = summary_df[
        "Capture Rate (%)"
    ].values  # Entspricht dem Market Value Factor
    curt_raw = summary_df["Curtailment (%)"].values
    subsidy_raw = summary_df["Fiscal Burden (EUR)"].values

    # --- NEU: Delta Subsidy berechnen ---
    subsidy_base = subsidy_raw[base_idx]
    delta_subsidy_raw = [v - subsidy_base for v in subsidy_raw]

    # --- 3. Formatierte Strings für die Anzeige ---
    mvf_values = [f"{v:.1f} %" for v in mvf_raw]
    curt_values = [f"{v:.1f} %" for v in curt_raw]
    subsidy_values = [f"{v:,.0f} €".replace(",", ".") for v in subsidy_raw]

    # Delta Subsidy formatieren (mit Vorzeichen)
    delta_subsidy_values = []
    for val in delta_subsidy_raw:
        if val > 0:
            delta_subsidy_values.append(f"+{val:,.0f} €".replace(",", "."))
        elif val < 0:
            delta_subsidy_values.append(f"{val:,.0f} €".replace(",", "."))
        else:
            delta_subsidy_values.append("0 €")

    # --- 4. Farben pro Spalte relativ zu "A" berechnen ---
    col_colors = []
    col_colors.append(["white"] * len(scenarios))  # Spalte 1: Namen bleiben weiß

    # Spalte 2: Market Value Factor (Höher = besser)
    mvf_min, mvf_max = min(mvf_raw), max(mvf_raw)
    mvf_base = mvf_raw[base_idx]
    col_colors.append(
        [
            get_relative_color(v, mvf_base, mvf_min, mvf_max, better="high")
            for v in mvf_raw
        ]
    )

    # Spalte 3: Curtailment (Niedriger = besser)
    curt_min, curt_max = min(curt_raw), max(curt_raw)
    curt_base = curt_raw[base_idx]
    col_colors.append(
        [
            get_relative_color(v, curt_base, curt_min, curt_max, better="low")
            for v in curt_raw
        ]
    )

    # Spalte 4 & 5: Subsidy Cost & Delta Subsidy (Niedriger = besser)
    sub_min, sub_max = min(subsidy_raw), max(subsidy_raw)
    sub_colors = [
        get_relative_color(v, subsidy_base, sub_min, sub_max, better="low")
        for v in subsidy_raw
    ]
    col_colors.append(sub_colors)  # Farbe für absolute Subventionskosten
    col_colors.append(sub_colors)  # Farbe für Delta (proportional identisch)

    # --- 5. Plotly Tabelle erstellen ---
    fig = go.Figure(
        data=[
            go.Table(
                header=dict(
                    values=[
                        "<b>Regulation</b><b><br>Scheme (Scenario)</b>",
                        "<b>Market Value</b><b><br>Factor</b>",
                        "<b>Curtailment</b>",
                        "<b>Subsidy Cost</b>",
                        "<b>Delta Subsidy Cost</b>",
                    ],
                    fill_color="#f0f2f6",
                    line_color="#dee2e6",
                    align="center",
                    font=dict(size=14, color="#333"),
                ),
                cells=dict(
                    values=[
                        scenarios,
                        mvf_values,
                        curt_values,
                        subsidy_values,
                        delta_subsidy_values,
                    ],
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
            text="Market Value, Curtailment and Fiscal Burden (Benchmarked to Scenario A)",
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
        <h2>System Effects and Fiscal Burden</h2>
        <p>This table displays the market value factor (capture rate), curtailment, and the fiscal burden (subsidy costs). 
        Green cells indicate an improvement for the energy system or the state compared to <strong>Scenario A</strong> 
        (e.g., lower subsidy costs), while red cells indicate a deterioration.</p>
        {html_chart}
    </div>
</body>
</html>
"""

    outname = os.path.join(out_dir, "Market_Subsidy_Table.html")
    with open(outname, "w", encoding="utf-8") as f:
        f.write(html_content)
