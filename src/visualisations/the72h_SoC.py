import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd
import os


def create_72h_dispatch_plot(
    results_dict: dict,
    summary_df: pd.DataFrame,
    df: pd.DataFrame,
    start_date: str,
    outname: str,
    bound: range = [-2.5, 52.5],
    out_dir: str = "dashboard_files",
):
    """
    Erstellt ein HTML-Dashboard mit zwei separaten Graphen untereinander.
    Graph 1: SoC & Spotpreis (Höhe reduziert).
    Graph 2: Power Balance (Höhe reduziert).
    """
    os.makedirs(out_dir, exist_ok=True)

    # --- 1. DATA PREPARATION ---
    if not pd.api.types.is_datetime64_any_dtype(df.index):
        df.index = pd.to_datetime(df.index)

    start_dt = pd.to_datetime(start_date)
    if df.index.tz is not None:
        start_dt = start_dt.tz_localize(df.index.tz)

    end_dt = start_dt + pd.Timedelta(hours=72)
    plot_df = df[(df.index >= start_dt) & (df.index < end_dt)].copy()

    if plot_df.empty:
        print(f"Warning: No data found for the 72h window starting at {start_date}.")
        return

    date_str_clean = start_dt.strftime("%Y-%m-%d")

    # ==========================================
    # GRAPH 1: SoC & SPOTPREIS
    # ==========================================
    fig1 = make_subplots(specs=[[{"secondary_y": True}]])

    colors = ["#000000", "#57cdeb", "#2ca02c", "#d62728"]
    for i, (name, scenario_data) in enumerate(results_dict.items()):
        color = colors[i % len(colors)]
        label = str(name).replace("_", " ").title()
        e_max_opt = (
            summary_df.loc[name, "Opt. Battery (kWh)"]
            if name in summary_df.index
            else 1.0
        )

        soc_full = (
            scenario_data["soc"]
            if isinstance(scenario_data, pd.DataFrame)
            else scenario_data
        )
        soc_sliced = soc_full.loc[plot_df.index]
        soc_percent = (
            (soc_sliced / e_max_opt * 100) if e_max_opt > 0 else (soc_sliced * 0)
        )

        fig1.add_trace(
            go.Scatter(
                x=soc_percent.index,
                y=soc_percent,
                name=f"SoC ({label})",
                mode="lines",
                line=dict(color=color, width=2.5),
                hovertemplate=f"{label}: %{{y:.1f}} %<extra></extra>",
            ),
            secondary_y=False,
        )

    fig1.add_trace(
        go.Scatter(
            x=plot_df.index,
            y=plot_df["spotprice"] * 100,
            name="Spot Price",
            mode="lines",
            line=dict(color="orange", width=2, dash="dash"),
            hovertemplate="Price: %{y:.2f} ct/kWh<extra></extra>",
        ),
        secondary_y=True,
    )

    fig1.update_layout(
        title=dict(text=f"Battery State & Spot Price ({start_date})", font_size=18),
        template="plotly_white",
        height=400,  # <--- HÖHE REDUZIERT
        margin=dict(l=40, r=40, t=60, b=20),
        hovermode="x unified",
        legend=dict(orientation="h", yanchor="top", y=-0.2, xanchor="center", x=0.5),
    )
    fig1.update_xaxes(tickformat="%a %H:%M")
    fig1.update_yaxes(
        title_text="SoC [%]", range=[-5, 105], zeroline=True, secondary_y=False
    )

    lower = (
        plot_df["spotprice"].min() * 100 - 5
        if plot_df["spotprice"].min() * 100 - 5 < 0
        else -5
    )
    fig1.update_yaxes(
        title_text="Spot Price [ct/kWh]",
        showgrid=True,
        zeroline=True,
        zerolinecolor="#D2B7B7",  # <--- Macht die Nulllinie schwarz
        zerolinewidth=1.5,
        secondary_y=True,
        range=bound,
    )

    # ==========================================
    # GRAPH 2: POWER BALANCE & RESIDUAL
    # ==========================================
    fig2 = go.Figure()

    res_load = plot_df["demand"] - plot_df["generation"]
    df_pos = res_load.clip(lower=0)
    df_neg = res_load.clip(upper=0)

    fig2.add_trace(
        go.Scatter(
            x=plot_df.index,
            y=plot_df["demand"],
            name="Demand",
            mode="lines",
            line=dict(width=1, color="gray"),
            fill="tozeroy",
            fillcolor="rgba(128, 128, 128, 0.15)",
            hovertemplate="Demand: %{y:.1f} kW<extra></extra>",
        )
    )
    fig2.add_trace(
        go.Scatter(
            x=plot_df.index,
            y=plot_df["generation"],
            name="PV Generation",
            mode="lines",
            line=dict(width=1, color="#ffcc00"),
            fill="tozeroy",
            fillcolor="rgba(255, 204, 0, 0.15)",
            hovertemplate="Generation: %{y:.1f} kW<extra></extra>",
        )
    )
    fig2.add_trace(
        go.Scatter(
            x=plot_df.index,
            y=df_pos,
            name="Residual Deficit",
            mode="lines",
            line=dict(width=0),
            fill="tozeroy",
            fillcolor="rgba(214, 39, 40, 0.3)",
            hovertemplate="Deficit: %{y:.1f} kW<extra></extra>",
        )
    )
    fig2.add_trace(
        go.Scatter(
            x=plot_df.index,
            y=df_neg,
            name="Residual Surplus",
            mode="lines",
            line=dict(width=0),
            fill="tozeroy",
            fillcolor="rgba(44, 160, 44, 0.3)",
            hovertemplate="Surplus: %{y:.1f} kW<extra></extra>",
        )
    )

    # Wir nutzen dieselben Farben wie in Graph 1 für optische Konsistenz
    colors = ["#000000", "#57cdeb", "#2ca02c", "#d62728"]

    for i, (name, scenario_data) in enumerate(results_dict.items()):
        color = colors[i % len(colors)]
        label = str(name).replace("_", " ").title()

        # Daten für das 72h-Fenster extrahieren (unterstützt DataFrame oder Dict)
        if isinstance(scenario_data, pd.DataFrame):
            import_series = scenario_data.loc[plot_df.index, "grid_import"]
            export_series = scenario_data.loc[plot_df.index, "grid_export"]
        else:
            import_series = scenario_data["grid_import"].loc[plot_df.index]
            export_series = scenario_data["grid_export"].loc[plot_df.index]

        # Trace für Grid Import (gepunktet)
        fig2.add_trace(
            go.Scatter(
                x=plot_df.index,
                y=import_series,
                name=f"Import ({label})",
                mode="lines",
                line=dict(color=color, width=1.5, dash="dot"),
                hovertemplate=f"{label} Import: %{{y:.1f}} kW<extra></extra>",
                legendgroup=label,  # Verknüpft die Legenden-Einträge dieses Szenarios
                legend="legend2",
            )
        )

        # Trace für Grid Export (gestrichelt)
        fig2.add_trace(
            go.Scatter(
                x=plot_df.index,
                y=export_series,
                name=f"Export ({label})",
                mode="lines",
                line=dict(color=color, width=1.5, dash="dash"),
                hovertemplate=f"{label} Export: %{{y:.1f}} kW<extra></extra>",
                legendgroup=label,
                legend="legend2",
            )
        )

    fig2.update_layout(
        title=dict(text=f"Power Balance & Residual Load ({start_date})", font_size=18),
        template="plotly_white",
        height=450,  # <--- Höhe ggf. minimal erhöhen, um Platz für 2 Legendenzeilen zu schaffen
        margin=dict(
            l=40, r=40, t=60, b=60
        ),  # <--- Den unteren Rand (b) etwas vergrößern
        hovermode="x unified",
        # Zeile 1: Standard-Legende (Demand, PV, Residuals)
        legend=dict(orientation="h", yanchor="top", y=-0.15, xanchor="center", x=0.5),
        # Zeile 2: Import & Export Legende
        legend2=dict(
            orientation="h",
            yanchor="top",
            y=-0.25,  # <--- Tiefer als die erste Zeile positioniert
            xanchor="center",
            x=0.5,
        ),
    )

    fig2.update_xaxes(tickformat="%a %H:%M")
    fig2.update_yaxes(title_text="Power [kW]", zeroline=True, zerolinecolor="black")

    # --- 3. HTML EXPORT (VERTIKAL) ---
    html_fig1 = fig1.to_html(
        full_html=False, include_plotlyjs=False, config={"responsive": True}
    )
    html_fig2 = fig2.to_html(
        full_html=False, include_plotlyjs=False, config={"responsive": True}
    )

    html_content = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <script src="https://cdn.plot.ly/plotly-2.32.0.min.js"></script>
    <style>
        body {{ font-family: Arial, sans-serif; background-color: #f4f6f9; padding: 20px; margin: 0; }}
        h2 {{ text-align: center; color: #333; margin-bottom: 30px; }}
        
        /* Container für vertikales Stacking */
        .dashboard-container {{
            display: flex;
            flex-direction: column; /* Sorgt für Untereinander-Anordnung */
            gap: 30px;
            width: 100%;
            max-width: 1200px;
            margin: auto;
        }}
        
        .chart-box {{
            width: 100%;
            background: #fff;
            border: 1px solid #ddd;
            border-radius: 10px;
            box-shadow: 0 4px 8px rgba(0,0,0,0.1);
            padding: 15px;
            box-sizing: border-box;
        }}
    </style>
</head>
<body>
    <h2>System Dispatch Behavior - 72h Window ({date_str_clean})</h2>
    <div class="dashboard-container">
        <div class="chart-box">
            {html_fig1}
        </div>
        <div class="chart-box">
            {html_fig2}
        </div>
    </div>

    <script>
        window.onload = function() {{
            setTimeout(function() {{
                window.dispatchEvent(new Event('resize'));
            }}, 150);
        }};
    </script>
</body>
</html>
"""

    out_path = os.path.join(out_dir, outname)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html_content)
