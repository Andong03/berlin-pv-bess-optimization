# src/visualisations/overview.py

import os
import pandas as pd


def create_S_F_0_table(
    summary_df: pd.DataFrame, config: dict, out_dir: str = "dashboard_files"
):
    """
    Erstellt eine HTML-Datei mit den optimierten Systemparametern.
    Die Einheiten stehen in der ersten Spalte, ausgewählte KPIs sind fett gedruckt,
    und die Reihenfolge entspricht der spezifizierten Vorgabe.
    """
    os.makedirs(out_dir, exist_ok=True)

    # --- Helfer für die Tabelle ---
    # Die Einheit ('unit') wurde entfernt, da sie nun fest in der Spaltenbeschriftung steht
    def get_val(s_key, col, fmt="{:.2f}"):
        if s_key in summary_df.index and col in summary_df.columns:
            val = summary_df.loc[s_key, col]
            if pd.isna(val) or (col == "Opt. Battery (kWh)" and val == 0):
                return "-"
            val_str = fmt.format(val)
            # Europäische Formatierung für Tausenderpunkte bei Ganzzahlen (aus 18,250 wird 18.250)
            if "{:,.0f}" in fmt:
                val_str = val_str.replace(",", ".")
            return val_str
        return "-"

    batt_capex = float(config.get("batt_capex_per_kwh", 500.0))

    def get_batt_cost(s_key):
        if s_key in summary_df.index and "Opt. Battery (kWh)" in summary_df.columns:
            val = summary_df.loc[s_key, "Opt. Battery (kWh)"]
            if pd.isna(val) or val == 0:
                return "-"
            formatted_val = f"{val * batt_capex:,.0f}".replace(",", ".")
            return formatted_val
        return "-"

    # Berechnet den Base Price aus dem Capture Price und dem Market Value Factor (Capture Rate)
    def get_base_price(s_key):
        if (
            s_key in summary_df.index
            and "Capture Price (ct/kWh)" in summary_df.columns
            and "Capture Rate (%)" in summary_df.columns
        ):
            cp = summary_df.loc[s_key, "Capture Price (ct/kWh)"]
            cr = summary_df.loc[s_key, "Capture Rate (%)"]
            if pd.notna(cp) and pd.notna(cr) and cr > 0:
                bp = cp / (cr / 100.0)
                return f"{bp:.2f}"
        return "-"

    # Die 6 neuen Szenarien aus dem DataFrame
    scenarios = list(summary_df.index)

    # Dynamischer HTML-Generator für die Zeilen
    def row_html(
        label,
        col_name,
        fmt="{:.2f}",
        is_bold=False,
        is_batt_cost=False,
        is_base_price=False,
    ):
        bold_cls = "font-bold" if is_bold else "font-normal"
        th_cls = f"text-left {bold_cls}".strip()
        td_cls = f"{bold_cls}".strip()

        html = f'            <tr>\n                <th class="{th_cls}">{label}</th>\n'
        for s in scenarios:
            if is_batt_cost:
                val_str = get_batt_cost(s)
            elif is_base_price:
                val_str = get_base_price(s)
            else:
                val_str = get_val(s, col_name, fmt)
            html += f'                <td class="{td_cls}">{val_str}</td>\n'
        html += "            </tr>\n"
        return html

    # --- HTML Struktur ---
    html_content = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
    body {{ font-family: Arial, sans-serif; background-color: white; padding: 20px; margin: 0; box-sizing: border-box; }}
    table {{
        border-collapse: collapse;
        width: 100%;
        max-width: 1300px;
        color: black;
        font-size: 14px;
        margin-bottom: 50px;
    }}
    th, td {{
        border: 1px solid black;
        padding: 8px 12px;
        text-align: center;
    }}
    .bg-blue {{ background-color: #d1eaf5; }}
    .text-left {{ text-align: left; }}
    .font-bold {{ font-weight: bold; }}
    .font-normal {{ font-weight: normal; }}
    .border-thick-bottom {{ border-bottom: 3px solid black; }}
    .border-thick-top {{ border-top: 3px solid black; }}
    h2 {{ font-family: Arial, sans-serif; color: #333; }}
</style>
</head>
<body>

<table>
    <thead>
        <tr>
            <th rowspan="2" class="bg-blue font-bold" style="vertical-align: middle; text-align: center;">Parameter</th>
            <th colspan="{len(scenarios)}" class="bg-blue font-bold">Regulatory Scenarios</th>
        </tr>
        <tr>
"""
    # Szenario-Namen als Spaltenköpfe generieren
    for s in scenarios:
        html_content += f'            <th class="bg-blue font-normal border-thick-bottom">{s}</th>\n'

    html_content += """        </tr>
    </thead>
    <tbody>
"""

    # --- Zeilen in der exakt geforderten Reihenfolge einfügen ---
    html_content += row_html("Battery size (kWh)", "Opt. Battery (kWh)", "{:.2f}")
    html_content += row_html("Battery cost (&euro;)", "", is_batt_cost=True)
    html_content += row_html("Battery Cycles", "Cycles", "{:.1f}")

    # Hervorgehobene Zeile: MVF
    html_content += row_html(
        "Market Value Factor (%)", "Capture Rate (%)", "{:.1f}", is_bold=True
    )

    html_content += row_html(
        "Capture Price (ct/kWh)", "Capture Price (ct/kWh)", "{:.2f}"
    )
    html_content += row_html("Base Price (ct/kWh)", "", is_base_price=True)

    # Hervorgehobene Zeile: Autarky
    html_content += row_html("Autarky/ SSI (%)", "Autarky (%)", "{:.1f}", is_bold=True)

    html_content += row_html("Amortisation (years)", "Payback (years)", "{:.1f}")

    html_content += row_html("Self-consumption (%)", "Self-Cons. (%)", "{:.1f}")

    # Hervorgehobene Zeile: NPV
    html_content += row_html("NPV (&euro;)", "NPV (EUR)", "{:,.0f}", is_bold=True)

    html_content += row_html("ROI (%)", "ROI (%)", "{:.1f}")

    # Hervorgehobene Zeile: Subsidy Cost
    html_content += row_html(
        "Subsidy Cost (&euro;)", "Fiscal Burden (EUR)", "{:,.0f}", is_bold=True
    )

    html_content += row_html("Imported Energy (MWh)", "Import (MWh)", "{:.2f}")
    html_content += row_html("Exported Energy (MWh)", "Export (MWh)", "{:.2f}")

    # Generated Energy (wird über alle Spalten verbunden, da sie in jedem Szenario identisch ist)
    val_gen = get_val(scenarios[0], "Gen (MWh)", "{:.2f}")
    html_content += f"""        <tr>
            <th class="text-left font-normal">Generated Energy (MWh)</th>
            <td colspan="{len(scenarios)}" class="font-normal">{val_gen}</td>
        </tr>
"""

    # Hervorgehobene Zeile: Curtailment Rate am Ende
    html_content += row_html(
        "Curtailment Rate (%)", "Curtailment (%)", "{:.1f}", is_bold=True
    )
    # Hervorgehobene Zeile: Curtailment Rate am Ende
    html_content += row_html("Welfare (EUR)", "Welfare (EUR)", "{:.1f}", is_bold=False)
    html_content += row_html(
        "Simultaneous IO (h)", "Simultaneous IO (h)", "{:.1f}", is_bold=False
    )
    html_content += row_html(
        "Delta NPV (EUR)", "Delta NPV (EUR)", "{:.0f}", is_bold=False
    )
    html_content += row_html(
        "Delta Subsidy Cost (EUR)", "Delta Subsidy Cost (EUR)", "{:.0f}", is_bold=False
    )
    html_content += row_html(
        "Delta Welfare (EUR)", "Delta Welfare (EUR)", "{:.0f}", is_bold=False
    )

    html_content += """    </tbody>
</table>

</body>
</html>
"""

    outname = os.path.join(out_dir, "S_F_0_results.html")
    with open(outname, "w", encoding="utf-8") as f:
        f.write(html_content)
