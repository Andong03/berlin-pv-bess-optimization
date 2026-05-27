import plotly.graph_objects as go
import pandas as pd
import os


def create_welfare_chart(summary_df: pd.DataFrame, out_dir: str = "dashboard_files"):
    """
    Welfare chart in the style of scenario_comparison.py:
    - Fiscal Burden stacks negatively from 0 (left bar, red)
    - NPV starts at the bottom of Fiscal Burden and builds upward (right bar, green)
    - The top of the NPV bar lands exactly at the Welfare value
    - Welfare marker confirms the net position
    - Delta Welfare table shown to the right of the chart
    """
    os.makedirs(out_dir, exist_ok=True)
    scenarios = summary_df.index.tolist()

    fiscal = summary_df["Fiscal Burden (EUR)"].values
    npv = summary_df["NPV (EUR)"].values
    welfare = summary_df["Welfare (EUR)"].values
    delta_w = summary_df["Delta Welfare (EUR)"].values

    fig = go.Figure()

    # --- Fiscal Burden: starts at 0, goes negative ---
    fig.add_trace(
        go.Bar(
            name="Fiscal Burden (Public Cost)",
            x=scenarios,
            y=-fiscal,
            base=0,
            marker_color="#de2d26",
            hovertemplate="Fiscal Burden: %{y:,.0f} €<extra></extra>",
        )
    )

    # --- NPV: starts at bottom of Fiscal Burden, builds upward ---
    # Top of this bar = -fiscal + npv = npv - fiscal = Welfare
    fig.add_trace(
        go.Bar(
            name="NPV (Private Gain)",
            x=scenarios,
            y=npv,
            base=-fiscal,
            marker_color="#31a354",
            hovertemplate="NPV: +%{y:,.0f} €<extra></extra>",
        )
    )

    # --- Welfare marker (aligns with top of NPV bar) ---
    fig.add_trace(
        go.Scatter(
            name="Net Welfare",
            x=scenarios,
            y=welfare,
            mode="markers+text",
            text=[
                f"<b>{v:,.0f} €</b><br><span style='color:#2ca02c'>{'+' if dw >= 0 else ''}{dw:,.0f} €</span>".replace(
                    ",", "."
                )
                for v, dw in zip(welfare, delta_w)
            ],
            textposition="top center",
            textfont=dict(size=11, color="black"),
            marker=dict(color="black", size=22, symbol="line-ew", line_width=3),
            hovertemplate="<b>Welfare: %{y:,.0f} €</b><extra></extra>",
        )
    )

    fig.add_hline(y=0, line_dash="dash", line_color="black", line_width=1.5)

    fig.update_layout(
        title=dict(
            text="Welfare Decomposition: Fiscal Burden vs. NPV",
            font_size=18,
        ),
        template="plotly_white",
        barmode="group",
        bargroupgap=0,
        bargap=0.35,
        height=420,
        width=700,
        margin=dict(l=60, r=40, t=70, b=40),
        yaxis=dict(
            title="Discounted Value [EUR]",
            showgrid=True,
            zeroline=False,
            range=[-5000, 16000],
        ),
        hovermode="x unified",
        legend=dict(
            orientation="h",
            yanchor="top",
            y=-0.15,
            xanchor="center",
            x=0.5,
        ),
    )

    chart_html = fig.to_html(full_html=False, include_plotlyjs=False)

    # --- Delta Welfare table rows ---
    table_rows = ""
    for scen, dw, w in zip(scenarios, delta_w, welfare):
        color = "#2ca02c" if dw >= 0 else "#d62728"
        sign = "+" if dw >= 0 else ""
        table_rows += f"""
        <tr>
            <td>{scen}</td>
            <td style="text-align:right">{w:,.0f} €</td>
            <td style="text-align:right; color:{color}; font-weight:bold">{sign}{dw:,.0f} €</td>
        </tr>"""

    html_content = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <script src="https://cdn.plot.ly/plotly-2.32.0.min.js"></script>
    <style>
        body {{
            font-family: Arial, sans-serif;
            background-color: white;
            padding: 20px;
        }}
        .chart-container {{
            border: 1px solid #ddd;
            border-radius: 10px;
            box-shadow: 0 4px 8px rgba(0,0,0,0.1);
            padding: 25px;
            max-width: 780px;
            margin-bottom: 40px;
            background: #fff;
        }}
        .table-container {{
            border: 1px solid #ddd;
            border-radius: 10px;
            box-shadow: 0 4px 8px rgba(0,0,0,0.1);
            padding: 25px;
            max-width: 420px;
            background: #fff;
        }}
        .table-container h3 {{
            margin: 0 0 10px 0;
            font-size: 15px;
            color: #333;
            border-bottom: 2px solid #333;
            padding-bottom: 6px;
        }}
        table {{
            width: 100%;
            border-collapse: collapse;
            font-size: 13px;
        }}
        th {{
            background: #f0f0f0;
            padding: 8px 12px;
            text-align: left;
            font-weight: bold;
            border-bottom: 1px solid #ccc;
        }}
        td {{
            padding: 8px 12px;
            border-bottom: 1px solid #eee;
        }}
        tr:last-child td {{
            border-bottom: none;
        }}
        .note {{
            font-size: 11px;
            color: #888;
            margin-top: 10px;
        }}
    </style>
</head>
<body>

    <div class="chart-container">
        <h2 style="margin-top:0">Welfare Decomposition</h2>
        <p style="color:#555; font-size:13px; margin-bottom:12px">
            The red bar shows the discounted fiscal burden (public subsidy cost).
            The green bar starts at that base and adds the private NPV — its top lands
            exactly at the net social Welfare. The marker confirms this position.
        </p>
        {chart_html}
    </div>

    <div class="table-container">
        <h3>Delta Welfare vs. Case A</h3>
        <table>
            <thead>
                <tr>
                    <th>Scenario</th>
                    <th style="text-align:right">Welfare</th>
                    <th style="text-align:right">Δ Welfare</th>
                </tr>
            </thead>
            <tbody>
                {table_rows}
            </tbody>
        </table>
        <p class="note">Δ Welfare = Welfare of scenario minus Welfare of Case A (Fixed Reference).</p>
    </div>

</body>
</html>
"""

    outname = os.path.join(out_dir, "Welfare_Chart.html")
    with open(outname, "w", encoding="utf-8") as f:
        f.write(html_content)
