import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.dates as mdates


def create_overview(df_all: pd.DataFrame, config: dict, kpi_dict: dict):
    """
    Erstellt das Dashboard.
    Angepasst auf Spaltennamen: 'generation', 'demand', 'spotprice'.
    """

    df = df_all.copy()

    # 0. Datenvorbereitung
    if not isinstance(df.index, pd.DatetimeIndex):
        df.index = pd.to_datetime(df.index)

    fixed_grid_price = config.get("power_price_eur_per_kwh", 0.40)
    eeg_price = config.get("eeg_fit_eur_per_kwh", 0.08)

    # Berechnung Self-Consumption falls nicht vorhanden
    # WICHTIG: Hier nutzen wir jetzt 'generation' und 'demand'
    if "self_consumption" not in df.columns:
        df["self_consumption"] = np.minimum(df["generation"], df["demand"])

    # 1. Figure Setup
    fig, axs = plt.subplots(2, 4, figsize=(24, 13), dpi=100)

    scenario_name = config.get("scenario_name", "Szenario Analyse")
    fig.suptitle(f"Overview: {scenario_name}", fontsize=20, fontweight="bold", y=0.98)

    # ==========================================================================
    # ZEILE 1 (Spalten 0-2): Kalenderwochen Plots
    # ==========================================================================
    weeks_to_plot = [6, 33, 45]

    for i, week in enumerate(weeks_to_plot):
        ax = axs[0, i]

        mask = df.index.isocalendar().week == week
        df_week = df[mask]

        if df_week.empty:
            ax.text(0.5, 0.5, f"Keine Daten KW {week}", ha="center")
        else:
            # Nutzt 'demand' und 'generation'
            ax.fill_between(
                df_week.index,
                df_week["demand"],
                color="#2c3e50",
                alpha=0.3,
                label="Last",
            )
            ax.fill_between(
                df_week.index,
                df_week["generation"],
                color="#f1c40f",
                alpha=0.6,
                label="PV",
            )

            ax.set_title(f"Kalenderwoche {week}", pad=15, fontsize=12)
            ax.set_ylabel("Leistung [kW]", fontsize=10)
            ax.grid(True, linestyle=":", alpha=0.5)

            # Datumsformat kurz: Tag.Monat
            ax.xaxis.set_major_formatter(mdates.DateFormatter("%d.%m"))
            plt.setp(ax.get_xticklabels(), rotation=45, ha="right", fontsize=9)

            if i == 0:
                ax.legend(loc="upper left", fontsize=9)

    # ==========================================================================
    # ZEILE 1 (Spalte 3): Config Tabelle
    # ==========================================================================
    ax_conf = axs[0, 3]
    ax_conf.axis("off")
    ax_conf.set_title("Configuration", pad=15, fontsize=12)

    conf_data = []
    ignore_keys = ["path", "profile", "scenario"]

    for k, v in config.items():
        if not any(x in k for x in ignore_keys):
            clean_key = k.replace("_eur_", " ").replace("_per_", "/").replace("_", " ")
            if len(clean_key) > 20:
                clean_key = clean_key[:20] + ".."
            val_str = f"{v:.4f}" if isinstance(v, float) else str(v)
            conf_data.append([clean_key, val_str])

    if conf_data:
        tbl = ax_conf.table(
            cellText=conf_data,
            colLabels=["Parameter", "Wert"],
            loc="center",
            cellLoc="left",
            bbox=[0.1, 0, 0.9, 0.9],
        )
        tbl.auto_set_font_size(False)
        tbl.set_fontsize(9)
        for cell in tbl._cells.values():
            cell.set_alpha(0)

    # ==========================================================================
    # ZEILE 2 (Spalte 0): Monatliche PV + Ersparnis
    # ==========================================================================
    ax_bar = axs[1, 0]

    df_monthly = df.resample("ME").sum()
    months = df_monthly.index.strftime("%b")

    # Nutzt 'generation'
    ax_bar.bar(months, df_monthly["generation"], color="#f39c12", alpha=0.7, label="PV")
    ax_bar.set_ylabel("Erzeugung [kWh]", color="#d35400", fontsize=10)
    ax_bar.tick_params(axis="y", labelcolor="#d35400", labelsize=9)
    ax_bar.tick_params(axis="x", labelsize=9, rotation=45)

    monthly_self_cons_kwh = df["self_consumption"].resample("ME").sum()
    monthly_savings_eur = monthly_self_cons_kwh * fixed_grid_price

    ax_line = ax_bar.twinx()
    ax_line.plot(
        months,
        monthly_savings_eur,
        color="#27ae60",
        marker="o",
        linewidth=2,
        label="Spar",
    )
    ax_line.set_ylabel("Gesparte Kosten [€]", color="#27ae60", fontsize=10)
    ax_line.tick_params(axis="y", labelcolor="#27ae60", labelsize=9)

    ax_bar.set_title("Ertrag & Ersparnis", pad=15, fontsize=12)

    # ==========================================================================
    # ZEILE 2 (Spalte 1): Stunden Spotpreis < EEG
    # ==========================================================================
    ax_spot = axs[1, 1]

    hours_below_eeg = (df["spotprice"] < eeg_price).resample("ME").sum()

    ax_spot.bar(months, hours_below_eeg, color="#c0392b", alpha=0.7)
    ax_spot.set_title(f"Stunden Spotpreis < EEG", pad=15, fontsize=12)
    ax_spot.set_ylabel("Anzahl Stunden", fontsize=10)
    ax_spot.tick_params(axis="both", labelsize=9, rotation=45)
    ax_spot.grid(axis="y", linestyle="--", alpha=0.5)

    # ==========================================================================
    # ZEILE 2 (Spalte 2): LEER
    # ==========================================================================
    axs[1, 2].axis("off")

    # ==========================================================================
    # ZEILE 2 (Spalte 3): KPI Tabelle
    # ==========================================================================
    ax_kpi = axs[1, 3]
    ax_kpi.axis("off")
    ax_kpi.set_title("KPI Results", pad=15, fontsize=12)

    # Mapping: (Anzeige-Name, Exakter Key im Dictionary)
    kpi_map = [
        ("Capture Rate", "Capture Rate"),
        ("Self-Consumption", "Self-Consumption Rate"),
        ("Self-Sufficiency", "Self-Sufficiency Index"),
        ("LCOE", "LCOE (EUR/kWh)"),
        # NPVs
        ("NPV (Fixed)", "NPV Fixed (EUR)"),
        ("NPV (Variable)", "NPV Variable (EUR)"),
        ("NPV (No Comp)", "NPV No Comp (EUR)"),
        # ROIs
        ("ROI (Fixed)", "ROI Fixed (%)"),
        ("ROI (Variable)", "ROI Variable (%)"),
        ("ROI (No Comp)", "ROI No Comp (%)"),
    ]

    kpi_data = []

    for label, dict_key in kpi_map:
        # Wert sicher holen (falls Key fehlt, "-" anzeigen)
        raw_val = kpi_dict.get(dict_key, "-")

        # Schöne Formatierung je nach Typ
        if isinstance(raw_val, (int, float)):

            # 1. ROI: Ist schon Prozent (z.B. 15.5), also NICHT mal 100 nehmen
            if "ROI" in dict_key:
                val_str = f"{raw_val:.1f} %"

            # 2. Rates & Indizes: Sind Faktoren (z.B. 0.35), also mal 100 nehmen
            elif "Rate" in dict_key or "Index" in dict_key:
                val_str = f"{raw_val * 100:.1f} %"

            # 3. NPVs: Währung ohne Nachkommastellen
            elif "NPV" in dict_key:
                val_str = f"{raw_val:,.0f} €"

            # 4. Standard (z.B. LCOE): 4 Nachkommastellen
            else:
                val_str = f"{raw_val:.4f}"
        else:
            val_str = str(raw_val)

        kpi_data.append([label, val_str])

    # Tabelle erstellen
    if kpi_data:
        tbl_kpi = ax_kpi.table(
            cellText=kpi_data,
            colLabels=["Metric", "Value"],
            loc="center",
            cellLoc="center",
            bbox=[0.1, 0.1, 0.9, 0.8],  # bbox für Platzierung
        )
        tbl_kpi.auto_set_font_size(False)
        tbl_kpi.set_fontsize(10)

        # Optik: Spaltenbreite anpassen
        tbl_kpi.auto_set_column_width(col=[0, 1])

        # Styling: Header fett und grau
        for (row, col), cell in tbl_kpi.get_celld().items():
            if row == 0:
                cell.set_text_props(weight="bold")
                cell.set_facecolor("#e0e0e0")
            cell.set_edgecolor("black")
            cell.set_linewidth(0.5)

    # Layout Adjustment
    plt.subplots_adjust(
        left=0.05, right=0.95, top=0.92, bottom=0.08, wspace=0.3, hspace=0.45
    )

    plt.show()
