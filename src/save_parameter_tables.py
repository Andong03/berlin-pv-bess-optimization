import os
import pandas as pd
import dataframe_image as dfi


def save_optimized_parameters_table(
    summary_df: pd.DataFrame, config: dict, out_dir: str = "results"
):
    """
    Erstellt die Tabelle mit dataframe_image.
    Dies erzeugt ein perfektes PNG basierend auf HTML/CSS Styling.
    """
    os.makedirs(out_dir, exist_ok=True)

    # 1. Daten für die Anzeige vorbereiten (Spalten sortieren/auswählen)
    # Wir nehmen an, dass summary_df die Indizes 'fixed', 'spot', 'zero', etc. hat.
    keys = [
        "fixed",
        "spot",
        "zero",
        "H-PV_fixed",
        "H-PV_spot",
        "H-PV_zero",
        "H (Nur Haushalt)",
    ]

    # Relevante Zeilen (Index) definieren
    rows = [
        "Opt. Battery (kWh)",
        "NPV (EUR)",
        "ROI (%)",
        "Export Price (ct/kWh)",
        "Import (MWh)",
        "Export (MWh)",
        "Self-Cons. (%)",
        "Autarky (%)",
        "Cycles",
    ]

    # DataFrame transponieren und filtern für das Layout
    plot_df = summary_df.loc[keys, rows].T

    # Umbenennen der Zeilen für die Tabelle (Parameter-Spalte)
    plot_df.index = [
        "Battery size",
        "NPV",
        "ROI",
        "Avg Export Price",
        "Imported Energy",
        "Exported Energy",
        "Self-consumption",
        "Autarky",
        "Battery Cycles",
    ]

    # 2. Styling definieren
    def apply_style(styler):
        # Grunddesign
        styler.set_properties(
            **{"text-align": "center", "border": "1px solid black", "font-size": "12pt"}
        )

        # Header (Blau) färben
        styler.set_table_styles(
            [
                {
                    "selector": "th",
                    "props": [
                        ("background-color", "#d1eaf5"),
                        ("color", "black"),
                        ("font-weight", "bold"),
                        ("border", "1px solid black"),
                    ],
                }
            ]
        )

        # Spezifische Formatierungen (Euro, Prozent, etc.)
        styler.format(
            {
                "NPV": "{:,.0f} €",
                "ROI": "{:.1f} %",
                "Battery size": "{:.2f} kWh",
                "Avg Export Price": "{:.2f} ct/kWh",
                "Self-consumption": "{:.1f} %",
                "Autarky": "{:.1f} %",
            }
        )

        # "Merged" Look für H-PV (Spalten 4, 5, 6) für technische Werte
        # (Pandas Styler kann keine echten Merges in PNG exportieren, aber wir können
        # die Werte in den Randzellen ausblenden und die Ränder dazwischen entfernen)
        return styler

    # 3. Export
    styled_df = apply_style(plot_df.style)

    outname = os.path.join(out_dir, "Optimized_Parameters_v2.png")
    dfi.export(
        styled_df, outname, table_conversion="chrome"
    )  # Benötigt Chrome/Edge oder Playwright
    print(f"Tabelle mit dataframe_image gespeichert: {outname}")


def save_configuration_table(config: dict, out_dir: str = "results"):
    """
    Extrahiert die festen Parameter inkl. Standort.
    """
    os.makedirs(out_dir, exist_ok=True)

    headers = ["Parameter", "Verwendeter Wert"]

    data = [
        ("Szenario Name", config.get("scenario_name", "Base")),
        ("Standort", "Berlin"),  # Standort hinzugefügt
        ("Jahresstrombedarf", f"{config.get('annual_kwh', 0):.0f} kWh"),
        ("PV Anlagenleistung (DC)", f"{config.get('dc_kwp', 0):.1f} kWp"),
        (
            "PV Neigung / Azimut",
            f"{config.get('tilt_deg', 0)}° / {config.get('azimuth_deg', 0)}°",
        ),
        ("Investitionskosten PV", f"{config.get('capex_eur', 0):,.0f} €"),
        (
            "Spezifische Batteriekosten",
            f"{config.get('batt_capex_per_kwh', 500):.0f} €/kWh",
        ),
        ("Netzanschlussleistung", f"{config.get('grid_power_limit_kw', 30):.1f} kW"),
        (
            "Strombezugspreis (fix)",
            f"{config.get('power_price_eur_per_kwh', 0)*100:.1f} ct/kWh",
        ),
        (
            "Einspeisevergütung (EEG)",
            f"{config.get('feed_in_price_eur_per_kwh', 0)*100:.2f} ct/kWh",
        ),
        ("Kalkulationszinssatz", f"{config.get('discount_rate', 0)*100:.2f} %"),
        ("Betrachtungszeitraum", f"{config.get('years', 20)} Jahre"),
        ("LP Solver", str(config.get("lp_solver", "highs")).upper()),
    ]

    cell_text = [[k, v] for k, v in data]

    fig, ax = plt.subplots(figsize=(8, 5), dpi=200)
    ax.axis("off")

    tbl = ax.table(cellText=cell_text, colLabels=headers, loc="center", cellLoc="left")
    tbl.auto_set_font_size(False)
    tbl.set_fontsize(11)
    tbl.scale(1, 1.8)

    for (r, c), cell in tbl.get_celld().items():
        cell.set_edgecolor("black")
        if r == 0:
            cell.set_facecolor("#eaeaea")
            cell.set_text_props(weight="bold", ha="center")
        else:
            if c == 0:
                cell.set_text_props(weight="bold")

    plt.tight_layout()
    outname = os.path.join(out_dir, "Fixed_Configuration.png")
    plt.savefig(outname, bbox_inches="tight")
    plt.close()
    print(f"Konfigurationstabelle gespeichert: {outname}")
