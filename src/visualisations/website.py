# src/build_website.py
import pandas as pd

# Visualization and output files
from visualisations.create_master_dashboard import create_master_dashboard
from visualisations.configurations import create_config_table
from visualisations.overview import create_S_F_0_table
from visualisations.battary_behaviour import save_battery_analysis
from visualisations.energy_balance import create_monthly_energy_balance
from visualisations.dashboard import create_random_graphs
from visualisations.baseline_2025_analysis import create_baseline_2025
from visualisations.scenario_comparison import create_scenario_comparison
from visualisations.ssi_payback import create_ssi_payback_table
from visualisations.battery_kpi_table import create_battery_kpi_table
from visualisations.the72h_SoC import create_72h_dispatch_plot
from visualisations.system_perspective import create_market_subsidy_table
from visualisations.sens_iday_price import create_sensitivity_comparison_dashboard
from visualisations.social_welfare import create_welfare_chart


def build_website(
    summary_df_full: pd.DataFrame,
    cfg: dict,
    results_dict: dict,
    df: pd.DataFrame,
    location: str,
    scenario_title: str,
) -> None:
    """
    Generiert alle HTML-Tabellen und Graphen und fasst sie in einem Master-Dashboard zusammen.
    """
    print("Erstelle Dashboards und Tabellen...")

    # 1. Generiere alle Einzelkomponenten
    create_S_F_0_table(summary_df_full, cfg)
    create_config_table(cfg)
    save_battery_analysis(results_dict, summary_df_full)
    create_monthly_energy_balance(results_dict, df)
    create_random_graphs(df, cfg)
    create_baseline_2025(df)
    create_scenario_comparison(summary_df_full)
    create_ssi_payback_table(summary_df_full)
    create_battery_kpi_table(summary_df_full, cfg)
    create_72h_dispatch_plot(
        results_dict, summary_df_full, df, "2025-01-15 00:00", "winter.html"
    )
    create_72h_dispatch_plot(
        results_dict, summary_df_full, df, "2025-06-30 00:00", "sommer.html"
    )
    create_72h_dispatch_plot(
        results_dict, summary_df_full, df, "2025-10-22 00:00", "spring_autumn.html"
    )
    create_72h_dispatch_plot(
        results_dict,
        summary_df_full,
        df,
        "2025-05-10 00:00",
        "negative_p.html",
        bound=[-32.5, 22.5],
    )
    create_72h_dispatch_plot(
        results_dict, summary_df_full, df, "2025-10-14 00:00", "positive_p.html"
    )
    create_market_subsidy_table(summary_df_full)
    create_sensitivity_comparison_dashboard(df, cfg)
    create_welfare_chart(summary_df_full)

    # 2. Definiere die Dateien, die ins Master-Dashboard eingebunden werden sollen
    my_plots = [
        "Welfare_Chart.html",
        "Sensitivity_Comparison.html",
        "S_F_0_results.html",
        "System_Config.html",
        "Baseline_2025.html",
        "Battery_Analysis.html",
        "Monthly_Energy_Balance.html",
        "random_graphen.html",
        "Scenario_Comparison.html",
        "SSI_Payback_Table.html",
        "Battery_KPI_Table.html",
        "Market_Subsidy_Table.html",
        # Behavior graphics
        "winter.html",
        "sommer.html",
        "spring_autumn.html",
        "negative_p.html",
        "positive_p.html",
    ]

    # 3. Baue das Master-Dashboard (nimmt die Einzeldateien und baut eine große HTML)
    create_master_dashboard(my_plots, cfg, location, scenario_title)
