import os
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import seaborn as sns


def create_battery_overview(results_dict: dict, summary_df: pd.DataFrame, config: dict):
    """
    Erstellt ein Vergleichs-Dashboard für die drei Szenarien.

    Neu: Nimmt 'summary_df' (das Ergebnis von compute_kpi_scenarios) entgegen,
    um NPV und ROI direkt in einer zweiten Tabelle anzuzeigen.
    """

    # 1. Setup & Design
    sns.set_theme(style="whitegrid")
    scenarios = list(results_dict.keys())
    # Farben: Fixed=Blau, Spot=Rot, Zero=Grün
    colors = {"fixed": "#3498db", "spot": "#e74c3c", "zero": "#2ecc71"}
    labels = {"fixed": "Fixed (EEG)", "spot": "Spot Opt.", "zero": "Zero Export"}

    os.makedirs("results", exist_ok=True)

    # Layout: 3 Zeilen. Unten (Zeile 2) teilen wir in 3 Spalten auf (Plot, Tab1, Tab2)
    fig = plt.figure(figsize=(24, 14), dpi=100)
    gs = fig.add_gridspec(3, 3, height_ratios=[1, 1, 1.2])

    fig.suptitle(
        f"Szenario-Vergleich: {config.get('scenario_name', 'Base')}",
        fontsize=22,
        fontweight="bold",
        y=0.96,
    )

    # ==========================================================================
    # ZEILE 1: SoC Analyse (Links: Tagesgang, Mitte: Dauerlinie, Rechts: Config)
    # ==========================================================================

    # 1.1 Tagesgang (Heatmap-Ersatz als Linien)
    ax_soc = fig.add_subplot(gs[0, 0])
    for name in scenarios:
        df = results_dict[name]
        # Gruppieren nach Stunde (0..23) -> Durchschnitt
        daily = (
            df.groupby(df.index.hour)["soc"].mean()
            / float(config["batt_E_max_kwh"])
            * 100
        )
        ax_soc.plot(
            daily.index,
            daily.values,
            label=labels[name],
            color=colors[name],
            linewidth=3,
        )

    ax_soc.set_title("Ø Täglicher Ladezustand (0-24h)", fontsize=14)
    ax_soc.set_ylabel("SoC [%]")
    ax_soc.set_xlabel("Uhrzeit")
    ax_soc.set_xticks(range(0, 25, 4))
    ax_soc.legend(loc="upper right", fontsize=10)

    # 1.2 Dauerlinie (Duration Curve)
    ax_dur = fig.add_subplot(gs[0, 1])
    for name in scenarios:
        df = results_dict[name]
        soc_sorted = np.sort(df["soc"] / float(config["batt_E_max_kwh"]) * 100)[::-1]
        x_axis = np.linspace(0, 100, len(soc_sorted))
        ax_dur.plot(
            x_axis, soc_sorted, label=labels[name], color=colors[name], linewidth=2
        )

    ax_dur.set_title("SoC Dauerlinie (Wie oft voll/leer?)", fontsize=14)
    ax_dur.set_ylabel("SoC [%]")
    ax_dur.set_xlabel("% der Zeit")

    # 1.3 Config Tabelle (Rechts oben)
    ax_conf = fig.add_subplot(gs[0, 2])
    ax_conf.axis("off")
    conf_data = [
        ["Batterie Kapazität", f"{config['batt_E_max_kwh']} kWh"],
        ["Ladeleistung", f"{config['batt_P_ch_max_kw']} kW"],
        ["Netzanschluss", f"{config.get('grid_power_limit_kw', '-')} kW"],
        [
            "Effizienz (Rountrip)",
            f"{config['batt_eta_ch']*config['batt_eta_dis']*100:.0f}%",
        ],
        ["Strompreis (Bezug)", f"{config['power_price_eur_per_kwh']} €/kWh"],
        ["Invest (CAPEX)", f"{config['capex_eur']} €"],
    ]
    tbl_conf = ax_conf.table(
        cellText=conf_data,
        colLabels=["Parameter", "Wert"],
        loc="center",
        bbox=[0.1, 0.1, 0.8, 0.8],
    )
    tbl_conf.auto_set_font_size(False)
    tbl_conf.set_fontsize(11)

    # ==========================================================================
    # ZEILE 2: Zoom in KW 22 (Sommer + Variable Preise)
    # ==========================================================================
    ax_zoom = fig.add_subplot(gs[1, :])
    week_idx = 22  # Mai/Juni

    # Referenzdaten für Spotpreis
    df_ref = results_dict["fixed"]
    mask = df_ref.index.isocalendar().week == week_idx

    if mask.sum() > 0:
        ax_zoom_r = ax_zoom.twinx()
        spot_week = df_ref.loc[mask, "spotprice"]
        # Negative Preise hervorheben
        ax_zoom_r.fill_between(
            spot_week.index,
            spot_week,
            0,
            where=(spot_week < 0),
            color="purple",
            alpha=0.15,
            label="Neg. Preis",
        )
        ax_zoom_r.plot(
            spot_week.index,
            spot_week,
            color="gray",
            linestyle="--",
            alpha=0.4,
            linewidth=1,
        )
        ax_zoom_r.set_ylabel("Spotpreis [€/MWh]", color="gray")

        for name in scenarios:
            soc_week = (
                results_dict[name].loc[mask, "soc"]
                / float(config["batt_E_max_kwh"])
                * 100
            )
            ax_zoom.plot(
                soc_week.index,
                soc_week,
                label=f"{labels[name]}",
                color=colors[name],
                linewidth=2,
            )

        ax_zoom.set_title(
            f"Detail-Blick: Batterieverhalten in KW {week_idx} (bei Preis-Schwankungen)",
            fontsize=14,
        )
        ax_zoom.set_ylabel("SoC [%]")
        ax_zoom.legend(loc="upper left")
        ax_zoom.xaxis.set_major_formatter(mdates.DateFormatter("%a %H:%M"))
    else:
        ax_zoom.text(0.5, 0.5, "Keine Daten für KW 22 gefunden", ha="center")

    # ==========================================================================
    # ZEILE 3: Finanzen & Tabellen
    # ==========================================================================

    # 3.1 Links: Balkendiagramm (Cashflow Jahr 1)
    ax_fin = fig.add_subplot(gs[2, 0])

    # Daten aus summary_df ziehen (falls vorhanden, sonst berechnen)
    savings = []
    revenues = []

    for s in scenarios:
        # Wir versuchen, die Werte aus dem übergebenen DF zu holen
        try:
            # summary_df Index ist der Szenario-Name (lower case: 'fixed', 'spot', 'zero')
            row = summary_df.loc[s]
            savings.append(row.get("Savings (EUR)", 0))
            revenues.append(row.get("Revenue (EUR)", 0))
        except KeyError:
            savings.append(0)
            revenues.append(0)

    x = np.arange(len(scenarios))
    ax_fin.bar(x, savings, width=0.4, label="Ersparnis (Eigenverbr.)", color="#27ae60")
    ax_fin.bar(
        x,
        revenues,
        width=0.4,
        bottom=savings,
        label="Markterlös (Export)",
        color="#f1c40f",
    )

    ax_fin.set_title("Cashflow Jahr 1", fontsize=14)
    ax_fin.set_xticks(x)
    ax_fin.set_xticklabels([labels[s] for s in scenarios])
    ax_fin.set_ylabel("EUR / Jahr")
    ax_fin.legend()

    # 3.2 Mitte: Tabelle PHYSIKALISCHE KPIs
    ax_tab_phy = fig.add_subplot(gs[2, 1])
    ax_tab_phy.axis("off")
    ax_tab_phy.set_title("Physikalische Kennzahlen", fontsize=12, fontweight="bold")

    phy_metrics = [
        "Gen (MWh)",
        "Import (MWh)",
        "Export (MWh)",
        "Self-Cons. (%)",
        "Autarky (%)",
        "Cycles",
    ]
    cell_text_phy = []

    for metric in phy_metrics:
        row = [metric]
        for s in scenarios:
            try:
                val = summary_df.loc[s, metric]
                row.append(str(val))
            except:
                row.append("-")
        cell_text_phy.append(row)

    cols = ["Metric"] + [s.capitalize() for s in scenarios]
    tbl_phy = ax_tab_phy.table(
        cellText=cell_text_phy, colLabels=cols, loc="center", bbox=[0.05, 0.1, 0.9, 0.8]
    )
    tbl_phy.auto_set_font_size(False)
    tbl_phy.set_fontsize(11)

    # 3.3 Rechts: Tabelle FINANZIELLE KPIs (NPV, ROI)
    ax_tab_fin = fig.add_subplot(gs[2, 2])
    ax_tab_fin.axis("off")
    ax_tab_fin.set_title(
        "Wirtschaftlichkeit (20 Jahre)", fontsize=12, fontweight="bold"
    )

    fin_metrics = ["NPV (EUR)", "ROI (%)", "Export Price (ct/kWh)"]
    cell_text_fin = []

    for metric in fin_metrics:
        row = [metric]
        for s in scenarios:
            try:
                val = summary_df.loc[s, metric]
                # Formatierung für NPV und ROI
                if "NPV" in metric:
                    row.append(f"{val:,.0f} €")
                elif "ROI" in metric:
                    row.append(f"{val:.1f} %")
                else:
                    row.append(str(val))
            except:
                row.append("-")
        cell_text_fin.append(row)

    tbl_fin = ax_tab_fin.table(
        cellText=cell_text_fin, colLabels=cols, loc="center", bbox=[0.05, 0.1, 0.9, 0.8]
    )
    tbl_fin.auto_set_font_size(False)
    tbl_fin.set_fontsize(11)

    # Styling: Spaltenbreiten anpassen
    tbl_phy.auto_set_column_width(col=[0, 1, 2, 3])
    tbl_fin.auto_set_column_width(col=[0, 1, 2, 3])

    # Speichern
    plt.tight_layout()
    plt.subplots_adjust(top=0.92, hspace=0.35, wspace=0.25)

    safe_name = str(config.get("scenario_name", "compare")).replace(" ", "_")
    outname = f"results/Comparison_{safe_name}.png"
    plt.savefig(outname)
    print(f"Dashboard saved to: {outname}")
    plt.close()
