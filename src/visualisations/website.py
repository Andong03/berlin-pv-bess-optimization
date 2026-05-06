# src/build_website.py
import pandas as pd

# Visualization and output files
from visualisations.create_master_dashboard import create_master_dashboard
from visualisations.configurations import create_config_table
from visualisations.overview import create_S_F_0_table
from visualisations.battary_behaviour import save_battery_analysis
from visualisations.energy_balance import create_monthly_energy_balance
from visualisations.dashboard import create_random_graphs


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

    # 2. Definiere die Dateien, die ins Master-Dashboard eingebunden werden sollen
    my_plots = [
        "S_F_0_results.html",
        "System_Config.html",
        "Battery_Analysis.html",
        "Monthly_Energy_Balance.html",
        "random_graphen.html",
    ]

    # 3. Baue das Master-Dashboard (nimmt die Einzeldateien und baut eine große HTML)
    create_master_dashboard(my_plots, cfg, location, scenario_title)
