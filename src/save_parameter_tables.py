import os
import pandas as pd
import matplotlib.pyplot as plt


def save_optimized_parameters_table(
    summary_df: pd.DataFrame, config: dict, out_dir: str = "results"
):
    """
    Erstellt eine formatierte Übersichtstabelle (als PNG) der Optimierungsergebnisse.
    Einheiten wandern in die Zellen, Euro-Zeichen wird genutzt und der Header
    ahmt "verbundene Zellen" nach.
    """
    os.makedirs(out_dir, exist_ok=True)

    scenarios = ["fixed", "spot", "zero"]

    # Helferfunktion: Holt den Wert, formatiert ihn und hängt die Einheit direkt an
    def get_val(s, col, unit="", fmt="{:.2f}"):
        if s in summary_df.index and col in summary_df.columns:
            val = summary_df.loc[s, col]
            # Strip entfernt unnötige Leerzeichen, falls unit leer ist
            return f"{fmt.format(val)} {unit}".strip()
        return "-"

    # Batteriekosten berechnen (mit € Zeichen)
    batt_capex = float(config.get("batt_capex_per_kwh", 500.0))

    def get_batt_cost(s):
        if s in summary_df.index and "Opt. Battery (kWh)" in summary_df.columns:
            val = summary_df.loc[s, "Opt. Battery (kWh)"] * batt_capex
            return f"{val:,.0f} €"
        return "-"

    # Zeilendaten: (Label ohne Einheit, Werte-Liste mit Einheit, Ist_Fett_gedruckt)
    row_data = [
        (
            "Battery size",
            [get_val(s, "Opt. Battery (kWh)", "kWh", "{:.2f}") for s in scenarios],
            True,
        ),
        ("Battery cost", [get_batt_cost(s) for s in scenarios], False),
        ("NPV", [get_val(s, "NPV (EUR)", "€", "{:,.0f}") for s in scenarios], True),
        ("ROI", [get_val(s, "ROI (%)", "%", "{:.1f}") for s in scenarios], False),
        (
            "Avg Export Price",
            [
                get_val(s, "Export Price (ct/kWh)", "ct/kWh", "{:.2f}")
                for s in scenarios
            ],
            True,
        ),
        (
            "Imported Energy",
            [get_val(s, "Import (MWh)", "MWh", "{:.2f}") for s in scenarios],
            False,
        ),
        (
            "Exported Energy",
            [get_val(s, "Export (MWh)", "MWh", "{:.2f}") for s in scenarios],
            False,
        ),
        (
            "Self-consumption",
            [get_val(s, "Self-Cons. (%)", "%", "{:.1f}") for s in scenarios],
            False,
        ),
        (
            "Autarky",
            [get_val(s, "Autarky (%)", "%", "{:.1f}") for s in scenarios],
            False,
        ),
        (
            "Battery Cycles",
            [get_val(s, "Cycles", "", "{:.1f}") for s in scenarios],
            False,
        ),  # Zyklen sind eine absolute Zahl
    ]

    # Header-Zeilen (Zeile 1 & 2 für die simulierten "Merged Cells")
    # Wir platzieren den Text "Renumeration-Scenario" in der mittleren Spalte (Spot),
    # damit er optisch über alle drei Spalten zentriert wird.
    cell_text = [
        ["Parameter", "", "Renumeration-Scenario", ""],
        ["", "Fixed (EEG)", "Market-price (Spot)", "Zero"],
    ]

    for label, values, is_bold in row_data:
        cell_text.append([label] + values)

    fig, ax = plt.subplots(figsize=(10, 5), dpi=200)
    ax.axis("off")

    tbl = ax.table(cellText=cell_text, loc="center", cellLoc="center")
    tbl.auto_set_font_size(False)
    tbl.set_fontsize(11)
    tbl.scale(1, 1.8)

    # Styling und Nachahmung von "Merged Cells"
    for (r, c), cell in tbl.get_celld().items():
        cell.set_edgecolor("black")

        # --- Header-Bereich (Hellblau, Fett) ---
        if r == 0 or r == 1:
            cell.set_facecolor("#d1eaf5")
            cell.set_text_props(weight="bold")

            # Spalte 1: "Parameter" vertikal über zwei Zeilen mergen
            if c == 0:
                cell.set_text_props(ha="left")
                if r == 0:
                    cell.visible_edges = "TLR"  # Nur Top, Left, Right Rand
                    cell.set_text_props(
                        va="bottom"
                    )  # Schiebt den Text optisch in die Mitte
                elif r == 1:
                    cell.visible_edges = "BLR"  # Nur Bottom, Left, Right Rand

            # Spalte 2,3,4: "Renumeration-Scenario" horizontal über drei Spalten mergen
            if r == 0 and c > 0:
                if c == 1:
                    cell.visible_edges = "LTB"  # Left, Top, Bottom
                elif c == 2:
                    cell.visible_edges = "TB"  # Nur Top, Bottom (hier liegt der Text)
                elif c == 3:
                    cell.visible_edges = "RTB"  # Right, Top, Bottom

        # --- Daten-Bereich ---
        else:
            data_row_idx = r - 2  # Offset wegen der 2 Header-Zeilen
            if c == 0:
                cell.set_text_props(ha="left")

            if row_data[data_row_idx][2]:
                cell.set_text_props(weight="bold")

    plt.tight_layout()
    outname = os.path.join(out_dir, "Optimized_Parameters.png")
    plt.savefig(outname, bbox_inches="tight")
    plt.close()
    print(f"Tabelle gespeichert: {outname}")


def save_configuration_table(config: dict, out_dir: str = "results"):
    """
    Extrahiert die festen Parameter aus der Config und speichert sie als PNG-Tabelle.
    """
    os.makedirs(out_dir, exist_ok=True)

    headers = ["Parameter", "Verwendeter Wert"]

    data = [
        ("Szenario Name", config.get("scenario_name", "Base")),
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
