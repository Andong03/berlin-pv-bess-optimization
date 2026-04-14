import os
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import seaborn as sns


def create_battery_overview(results_dict: dict, summary_df: pd.DataFrame, config: dict):
    """
    Erstellt ein Vergleichs-Dashboard für die drei Szenarien.
    Die Tabelle oben rechts zeigt nun die spezifischen Kosten und Konfigurationen
    aller drei Szenarien im Vergleich.
    """

    # 1. Setup & Design
    sns.set_theme(style="whitegrid")
    scenarios = list(results_dict.keys())
    colors = {"fixed": "#3498db", "spot": "#e74c3c", "zero": "#2ecc71"}
    labels = {"fixed": "Fixed (EEG)", "spot": "Spot Opt.", "zero": "Zero Export"}

    os.makedirs("results", exist_ok=True)

    fig = plt.figure(figsize=(24, 14), dpi=100)
    gs = fig.add_gridspec(3, 3, height_ratios=[1, 1, 1.2])

    fig.suptitle(
        f"Szenario-Vergleich: {config.get('scenario_name', 'System Optimierung')}",
        fontsize=22,
        fontweight="bold",
        y=0.96,
    )

    # Helfer für den Zugriff auf Summary-Daten (verhindert den "Strich"-Fehler)
    def get_s_val(s_name, key, unit="", fmt="{:.2f}"):
        if s_name in summary_df.index and key in summary_df.columns:
            val = summary_df.loc[s_name, key]
            return f"{fmt.format(val)} {unit}"
        return "-"

    # ==========================================================================
    # ZEILE 1: SoC Analyse & Konfig-Vergleich
    # ==========================================================================

    # 1.1 Ø Täglicher SoC
    ax_soc = fig.add_subplot(gs[0, 0])
    for name in scenarios:
        df = results_dict[name]
        # Dynamisches E_max für die Prozent-Skalierung nutzen
        e_max_opt = (
            summary_df.loc[name, "Opt. Battery (kWh)"]
            if name in summary_df.index
            else 1.0
        )
        if e_max_opt > 0:
            daily = df.groupby(df.index.hour)["soc"].mean() / e_max_opt * 100
            ax_soc.plot(
                daily.index,
                daily.values,
                label=labels[name],
                color=colors[name],
                linewidth=3,
            )

    ax_soc.set_title("Ø Täglicher Ladezustand (0-24h)", fontsize=14)
    ax_soc.set_ylabel("SoC [%]")
    ax_soc.set_xticks(range(0, 25, 4))
    ax_soc.legend(loc="upper right", fontsize=10)

    # 1.2 SoC Dauerlinie
    ax_dur = fig.add_subplot(gs[0, 1])
    for name in scenarios:
        df = results_dict[name]
        e_max_opt = (
            summary_df.loc[name, "Opt. Battery (kWh)"]
            if name in summary_df.index
            else 1.0
        )
        if e_max_opt > 0:
            soc_sorted = np.sort(df["soc"] / e_max_opt * 100)[::-1]
            ax_dur.plot(
                np.linspace(0, 100, len(soc_sorted)),
                soc_sorted,
                color=colors[name],
                linewidth=2,
            )

    ax_dur.set_title("SoC Dauerlinie (Auslastung)", fontsize=14)
    ax_dur.set_ylabel("SoC [%]")

    # 1.3 Vergleichstabelle der System-Konfiguration (Rechts oben)
    ax_conf = fig.add_subplot(gs[0, 2])
    ax_conf.axis("off")

    # Hier berechnen wir die Batteriekosten direkt für die Anzeige
    batt_unit_cost = float(config.get("batt_capex_per_kwh", 500.0))
    pv_capex = float(config.get("capex_eur", 0.0))

    conf_data = [
        [
            "Optimierte Batterie",
            get_s_val("fixed", "Opt. Battery (kWh)", "kWh"),
            get_s_val("spot", "Opt. Battery (kWh)", "kWh"),
            get_s_val("zero", "Opt. Battery (kWh)", "kWh"),
        ],
        [
            "PV Investition",
            f"{pv_capex:,.0f} €",
            f"{pv_capex:,.0f} €",
            f"{pv_capex:,.0f} €",
        ],
        [
            "Batterie Investition",
            (
                f"{summary_df.loc['fixed', 'Opt. Battery (kWh)'] * batt_unit_cost:,.0f} €"
                if "fixed" in summary_df.index
                else "-"
            ),
            (
                f"{summary_df.loc['spot', 'Opt. Battery (kWh)'] * batt_unit_cost:,.0f} €"
                if "spot" in summary_df.index
                else "-"
            ),
            (
                f"{summary_df.loc['zero', 'Opt. Battery (kWh)'] * batt_unit_cost:,.0f} €"
                if "zero" in summary_df.index
                else "-"
            ),
        ],
        [
            "Gesamt CAPEX",
            get_s_val("fixed", "Total Capex (EUR)", "€", "{:,.0f}"),
            get_s_val("spot", "Total Capex (EUR)", "€", "{:,.0f}"),
            get_s_val("zero", "Total Capex (EUR)", "€", "{:,.0f}"),
        ],
        [
            "Einspeisung (Ø)",
            f"{config.get('feed_in_price_eur_per_kwh', 0)*100:.1f} ct",
            "Variable",
            "0.0 ct",
        ],
        [
            "Strompreis (Bezug)",
            f"{config.get('power_price_eur_per_kwh', 0)*100:.1f} ct",
            f"{config.get('power_price_eur_per_kwh', 0)*100:.1f} ct",
            f"{config.get('power_price_eur_per_kwh', 0)*100:.1f} ct",
        ],
    ]

    col_labels = ["Parameter", "Fixed (EEG)", "Spot Opt.", "Zero Export"]
    tbl_conf = ax_conf.table(
        cellText=conf_data, colLabels=col_labels, loc="center", bbox=[0, 0, 1, 1]
    )
    tbl_conf.auto_set_font_size(False)
    tbl_conf.set_fontsize(10)
    # Header Styling
    for (r, c), cell in tbl_conf.get_celld().items():
        if r == 0:
            # 1. Text formatieren
            cell.set_text_props(weight="bold", color="white")
            # 2. Zellen-Hintergrund und Rahmen formatieren
            cell.set_facecolor("#2c3e50")
            cell.set_edgecolor("black")

    # ==========================================================================
    # ZEILE 2: Zeitverlauf (Zoom)
    # ==========================================================================
    ax_zoom = fig.add_subplot(gs[1, :])
    week_idx = 22
    mask = results_dict["fixed"].index.isocalendar().week == week_idx

    if mask.sum() > 0:
        ax_zoom_r = ax_zoom.twinx()
        spot_week = results_dict["fixed"].loc[mask, "spotprice"]
        ax_zoom_r.plot(
            spot_week.index,
            spot_week,
            color="gray",
            linestyle="--",
            alpha=0.3,
            label="Spotpreis",
        )
        ax_zoom_r.set_ylabel("Spotpreis [€/MWh]", color="gray")

        for name in scenarios:
            e_max_opt = (
                summary_df.loc[name, "Opt. Battery (kWh)"]
                if name in summary_df.index
                else 1.0
            )
            soc_week = results_dict[name].loc[mask, "soc"] / e_max_opt * 100
            ax_zoom.plot(
                soc_week.index,
                soc_week,
                label=labels[name],
                color=colors[name],
                linewidth=2,
            )

        ax_zoom.set_title(
            f"Detail-Ansicht: Batterieverhalten in KW {week_idx}", fontsize=14
        )
        ax_zoom.set_ylabel("SoC [%]")
        ax_zoom.legend(loc="upper left")
        ax_zoom.xaxis.set_major_formatter(mdates.DateFormatter("%a %H:%M"))

    # ==========================================================================
    # ZEILE 3: Finanzen & Kennzahlen
    # ==========================================================================

    # 3.1 Cashflow Balken
    ax_fin = fig.add_subplot(gs[2, 0])
    x = np.arange(len(scenarios))
    sav = [
        summary_df.loc[s, "Savings (EUR)"] if s in summary_df.index else 0
        for s in scenarios
    ]
    rev = [
        summary_df.loc[s, "Revenue (EUR)"] if s in summary_df.index else 0
        for s in scenarios
    ]

    ax_fin.bar(x, sav, width=0.5, label="Ersparnis (Bezug)", color="#27ae60")
    ax_fin.bar(
        x, rev, width=0.5, bottom=sav, label="Erlös (Einspeisung)", color="#f1c40f"
    )
    ax_fin.set_ylabel("EUR / Jahr")
    ax_fin.set_xticks(x)
    ax_fin.set_xticklabels([labels[s] for s in scenarios])
    ax_fin.legend()

    # 3.2 Tabelle Physikalisch
    ax_tab_p = fig.add_subplot(gs[2, 1])
    ax_tab_p.axis("off")
    p_metrics = [
        "Gen (MWh)",
        "Import (MWh)",
        "Export (MWh)",
        "Self-Cons. (%)",
        "Autarky (%)",
        "Cycles",
    ]
    p_data = [[m] + [get_s_val(s, m) for s in scenarios] for m in p_metrics]
    tbl_p = ax_tab_p.table(
        cellText=p_data, colLabels=col_labels, loc="center", bbox=[0, 0, 1, 0.9]
    )
    tbl_p.set_fontsize(10)

    # 3.3 Tabelle Wirtschaftlich
    ax_tab_f = fig.add_subplot(gs[2, 2])
    ax_tab_f.axis("off")
    f_metrics = ["NPV (EUR)", "ROI (%)", "Export Price (ct/kWh)"]
    f_data = [[m] + [get_s_val(s, m) for s in scenarios] for m in f_metrics]
    tbl_f = ax_tab_f.table(
        cellText=f_data, colLabels=col_labels, loc="center", bbox=[0, 0, 1, 0.9]
    )
    tbl_f.set_fontsize(10)

    plt.tight_layout()
    plt.subplots_adjust(top=0.92, hspace=0.4)

    outname = f"results/Comparison_{config.get('scenario_name', 'System')}.png"
    plt.savefig(outname)
    plt.close()
    print(f"Dashboard gespeichert: {outname}")
