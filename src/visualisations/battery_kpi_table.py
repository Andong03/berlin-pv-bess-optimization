import plotly.graph_objects as go
import pandas as pd
import os


def create_battery_kpi_table(
    summary_df: pd.DataFrame, config: dict, out_dir: str = "dashboard_files"
):
    """
    Erstellt eine Tabelle für technische Batterie-KPIs.
    Berechnet die Batteriekosten dynamisch aus der Kapazität und dem Preis pro kWh.
    """
    os.makedirs(out_dir, exist_ok=True)
    scenarios = summary_df.index.tolist()

    # --- 1. Daten extrahieren ---
    batt_sizes = summary_df["Opt. Battery (kWh)"].values
    cycles_values = [f"{v:.1f}" for v in summary_df["Cycles"]]

    # Spezifische Kosten aus der Config holen (Fallback auf 0, falls nicht vorhanden)
    cost_per_kwh = float(config.get("batt_capex_per_kwh", 0))

    # --- 2. Batteriekosten berechnen ---
    # Berechnung: Größe (kWh) * Preis (€/kWh)
    batt_costs = [v * cost_per_kwh for v in batt_sizes]

    # Formatierung für die Tabelle (z.B. 4.500 €)
    batt_costs_formatted = [f"{v:,.0f} €".replace(",", ".") for v in batt_costs]
    batt_sizes_formatted = [f"{v:.1f} kWh" for v in batt_sizes]

    # --- 3. Plotly Tabelle erstellen ---
    fig = go.Figure(
        data=[
            go.Table(
                header=dict(
                    values=[
                        "<b>Regulation Scheme (Scenario)</b>",
                        "<b>Battery Size</b>",
                        "<b>Battery Investment</b>",
                        "<b>Eq. Full Cycles per year</b>",
                    ],
                    fill_color="#f0f2f6",
                    line_color="#dee2e6",
                    align="center",
                    font=dict(size=14, color="#333"),
                ),
                cells=dict(
                    values=[
                        scenarios,
                        batt_sizes_formatted,
                        batt_costs_formatted,
                        cycles_values,
                    ],
                    fill_color="white",
                    line_color="#dee2e6",
                    align="center",
                    font=dict(size=13, color="black"),
                    height=30,
                ),
            )
        ]
    )

    fig.update_layout(
        title=dict(text="Technical System Sizing and Battery Investment", font_size=20),
        margin=dict(l=20, r=20, t=60, b=20),
        height=300,
    )

    # --- 4. HTML Export ---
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
        <h2>5.2.2 System Configuration and Storage Costs</h2>
        <p>This table displays the optimized battery capacities and the corresponding investment costs, 
        calculated based on a specific price of {cost_per_kwh} €/kWh.</p>
        {html_chart}
    </div>
</body>
</html>
"""

    outname = os.path.join(out_dir, "Battery_KPI_Table.html")
    with open(outname, "w", encoding="utf-8") as f:
        f.write(html_content)
