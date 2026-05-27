# src/visualisations/sensitivity_dashboard.py

import sys
import os
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import numpy as np

# Pfad anpassen, damit wir imports aus src/ machen können
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import config as cfgmod
from main import run_simulation


def collect_sweep_data(hardware_case="Standard Household"):
    """
    Sammelt alle Daten aus dem Cache mithilfe der existierenden run_simulation Funktion.
    Sortiert sie direkt in drei Dictionaries: dp, alpha, gamma.
    """
    print("Sammle Daten für das Dashboard...")

    # Listen zum Speichern der DataFrames zusammen mit dem X-Wert
    data_dp = []
    data_alpha = []
    data_gamma = []

    for sens_key, params in cfgmod.SENSITIVITIES.items():
        if not sens_key.startswith("Sweep_"):
            continue

        # Wir nutzen den Cache! Das geht in Millisekunden.
        out = run_simulation(
            location="Berlin",
            hardware_case=hardware_case,
            sensitivity_case=sens_key,
            use_cache=True,
        )

        kpi_df = out["kpi_full"]

        if sens_key.startswith("Sweep_DP_"):
            data_dp.append({"x_val": params["dp"], "kpis": kpi_df})
        elif sens_key.startswith("Sweep_Alpha_"):
            data_alpha.append({"x_val": params["alpha"], "kpis": kpi_df})
        elif sens_key.startswith("Sweep_Gamma_"):
            data_gamma.append({"x_val": params["gamma"], "kpis": kpi_df})

    # Jeweils nach dem X-Wert sortieren, damit die Linien im Plot richtig gezogen werden
    data_dp = sorted(data_dp, key=lambda d: d["x_val"])
    data_alpha = sorted(data_alpha, key=lambda d: d["x_val"])
    data_gamma = sorted(data_gamma, key=lambda d: d["x_val"])

    return data_dp, data_alpha, data_gamma


def build_sensitivity_dashboard():
    hardware_case = "Standard Household"
    data_dp, data_alpha, data_gamma = collect_sweep_data(hardware_case)

    if not data_dp or not data_alpha or not data_gamma:
        print(
            "WARNUNG: Keine Sweep-Daten gefunden. Hast du die 1D-Sweeps in main.py einmal durchlaufen lassen?"
        )
        return

    # ==========================================
    # KPI KONFIGURATION
    # ==========================================
    # LINKS: Dein gewünschter Name im Plot | RECHTS: Der exakte Spaltenname in kpi_full
    # BITTE HIER DIE EXAKTEN SPALTENNAMEN DEINES DATAFRAMES EINTRAGEN!
    # ==========================================
    # KPI KONFIGURATION
    # ==========================================
    # LINKS: Dein gewünschter Name im Plot | RECHTS: Der exakte Spaltenname in kpi_full
    kpi_mapping = {
        # Economic KPIs
        "NPV": "NPV (EUR)",
        "ROI": "ROI (%)",
        "Amortization Time": "Payback (years)",
        # Social KPIs and deltas
        "Subsidy Cost": "Fiscal Burden (EUR)",
        "Welfare": "Welfare (EUR)",
        "Delta NPV": "Delta NPV (EUR)",
        "Delta Subsidy Cost": "Delta Subsidy Cost (EUR)",
        "delta Welfare": "Delta Welfare (EUR)",
        # Behavioral KPIs
        "Battery Size": "Opt. Battery (kWh)",
        "Full Cycles per Year": "Cycles",
        "Self-Sufficiency (SSI)": "Autarky (%)",
        "Market Value Factor": "Capture Rate (%)",
        "Curtailment": "Curtailment (%)",
        "Sim. Import/Export (h)": "Simultaneous IO (h)",
        # Other
        "Imported Energy": "Import (MWh)",
        "Exported Energy": "Export (MWh)",
        "Export Revenue": "Export Revenue (EUR)",
        "Saved Import": "Saved Import (EUR)",
    }

    kpi_titles = list(kpi_mapping.keys())
    kpi_columns = list(kpi_mapping.values())
    rows = len(kpi_titles)

    # Konstante Farben für die Regulierungs-Cases, damit es übersichtlich bleibt
    case_colors = {
        "A: Fixed Reference": "#000000",  # Blau
        "B: Dynamic Import": "#57cdeb",  # Orange
        "C: Dynamic Export": "#2ca02c",  # Grün
        "D: Full Market": "#d62728",  # Rot
    }

    # Ermittle alle vorhandenen Cases aus dem ersten Datensatz
    cases = data_dp[0]["kpis"].index.tolist()

    # ==========================================
    # SUBPLOTS ERSTELLEN
    # ==========================================
    # Wir machen shared_yaxes=True pro Zeile!
    fig = make_subplots(
        rows=rows,
        cols=3,
        shared_yaxes=False,
        vertical_spacing=0.02,
        horizontal_spacing=0.04,
        column_titles=[
            "Sensitivität: Basispreis (DP)",
            "Sensitivität: Volatilität (Alpha)",
            "Sensitivität: Kannibalisierung (Gamma)",
        ],
        # row_titles=kpi_titles,
    )

    # Wir iterieren durch jede Zeile (jeden KPI)
    for row_idx, (title, col_name) in enumerate(kpi_mapping.items(), 1):

        # Iteration über die 4 Regulierungs-Fälle
        for case in cases:
            color = case_colors.get(case, "#000000")

            # Legende nur beim allerersten Plot (NPV, Spalte 1) einblenden
            show_leg = True if (row_idx == 1 and case == cases[0]) else False
            # Wir zeigen die Legende für jeden Case exakt einmal an
            show_leg = True if row_idx == 1 else False

            # --- SPALTE 1: DP Sweep ---
            x_dp = [d["x_val"] for d in data_dp]
            try:
                y_dp = [d["kpis"].loc[case, col_name] for d in data_dp]
            except KeyError:
                y_dp = [0] * len(x_dp)  # Fallback, falls Spalte nicht existiert

            fig.add_trace(
                go.Scatter(
                    x=x_dp,
                    y=y_dp,
                    mode="lines+markers",
                    name=case,
                    legendgroup=case,
                    line=dict(color=color),
                    showlegend=show_leg,
                ),
                row=row_idx,
                col=1,
            )

            # --- SPALTE 2: Alpha Sweep ---
            x_alpha = [d["x_val"] for d in data_alpha]
            try:
                y_alpha = [d["kpis"].loc[case, col_name] for d in data_alpha]
            except KeyError:
                y_alpha = [0] * len(x_alpha)

            fig.add_trace(
                go.Scatter(
                    x=x_alpha,
                    y=y_alpha,
                    mode="lines+markers",
                    name=case,
                    legendgroup=case,
                    line=dict(color=color),
                    showlegend=False,
                ),
                row=row_idx,
                col=2,
            )

            # --- SPALTE 3: Gamma Sweep ---
            x_gamma = [d["x_val"] for d in data_gamma]
            try:
                y_gamma = [d["kpis"].loc[case, col_name] for d in data_gamma]
            except KeyError:
                y_gamma = [0] * len(x_gamma)

            fig.add_trace(
                go.Scatter(
                    x=x_gamma,
                    y=y_gamma,
                    mode="lines+markers",
                    name=case,
                    legendgroup=case,
                    line=dict(color=color),
                    showlegend=False,
                ),
                row=row_idx,
                col=3,
            )
        fig.update_yaxes(title_text=f"<b>{title}</b>", row=row_idx, col=1)

        # --- SPALTE 1: Delta P (Base bei 0) ---
        fig.update_xaxes(title_text="Δp [EUR/kWh]", zeroline=False, row=row_idx, col=1)
        fig.add_vline(
            x=0,
            line_color="#E2E2E2",
            line_width=1,
            line_dash="dash",
            row=row_idx,
            col=1,
        )

        # --- SPALTE 2: Alpha (Base bei 1) ---
        fig.update_xaxes(
            title_text="Alpha (Spread)", zeroline=False, row=row_idx, col=2
        )
        fig.add_vline(
            x=1,
            line_color="#E2E2E2",
            line_width=1,
            line_dash="dash",
            row=row_idx,
            col=2,
        )

        # --- SPALTE 3: Gamma (Base bei 0) ---
        fig.update_xaxes(
            title_text="Gamma (Cannibalization)", zeroline=False, row=row_idx, col=3
        )
        fig.add_vline(
            x=0,
            line_color="#E2E2E2",
            line_width=1,
            line_dash="dash",
            row=row_idx,
            col=3,
        )

    # ==========================================
    # LAYOUT ANPASSEN & SPEICHERN
    # ==========================================
    fig.update_layout(
        title="Sensitivitätsanalyse Dashboard",
        height=7000,  # 3000 Pixel Höhe sind wichtig bei 10 Zeilen!
        # width=1800,
        template="plotly_white",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )

    output_file = "sensitivity_dashboard_master.html"
    fig.write_html(output_file)
    print(f"Dashboard erfolgreich erstellt: {os.path.abspath(output_file)}")


if __name__ == "__main__":
    build_sensitivity_dashboard()
