import os
import pandas as pd


def create_S_F_0_table(
    summary_df: pd.DataFrame, config: dict, out_dir: str = "dashboard_files"
):
    """
    Erstellt eine HTML-Datei mit den optimierten Systemparametern.
    """
    os.makedirs(out_dir, exist_ok=True)

    # --- Helfer für die Tabelle ---
    def get_val(s_key, col, unit="", fmt="{:.2f}"):
        if s_key in summary_df.index and col in summary_df.columns:
            val = summary_df.loc[s_key, col]
            if pd.isna(val) or (col == "Opt. Battery (kWh)" and val == 0):
                return "-"
            return f"{fmt.format(val)} {unit}".strip()
        return "-"

    batt_capex = float(config.get("batt_capex_per_kwh", 500.0))

    def get_batt_cost(s_key):
        if s_key in summary_df.index and "Opt. Battery (kWh)" in summary_df.columns:
            val = summary_df.loc[s_key, "Opt. Battery (kWh)"]
            if pd.isna(val) or val == 0:
                return "-"
            return f"{val * batt_capex:,.0f} &euro;"
        return "-"

    # --- HTML Struktur ---
    html_content = f"""
    <!DOCTYPE html>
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
                <th colspan="7" class="bg-blue font-bold">Technical Case</th>
            </tr>
            <tr>
                <th colspan="3" class="bg-blue font-bold">Household-PV-Battery (H-PV-B)</th>
                <th colspan="3" class="bg-blue font-bold">Household-PV (H-PV)</th>
                <th class="bg-blue font-bold">Household (H)</th>
            </tr>
            <tr>
                <th class="bg-blue text-left font-normal border-thick-bottom">Renumeration</th>
                <th class="bg-blue font-normal border-thick-bottom">Fixed</th>
                <th class="bg-blue font-normal border-thick-bottom">Spot-Price</th>
                <th class="bg-blue font-normal border-thick-bottom">Zero</th>
                <th class="bg-blue font-normal border-thick-bottom">Fixed</th>
                <th class="bg-blue font-normal border-thick-bottom">Spot-Price</th>
                <th class="bg-blue font-normal border-thick-bottom">Zero</th>
                <th class="bg-blue font-normal border-thick-bottom">-</th>
            </tr>
        </thead>
        <tbody>
            <tr>
                <th class="text-left font-bold border-thick-top">NPV</th>
                <td class="font-bold border-thick-top">{get_val("fixed", "NPV (EUR)", "&euro;", "{:,.0f}")}</td>
                <td class="font-bold border-thick-top">{get_val("spot", "NPV (EUR)", "&euro;", "{:,.0f}")}</td>
                <td class="font-bold border-thick-top">{get_val("zero", "NPV (EUR)", "&euro;", "{:,.0f}")}</td>
                <td class="font-bold border-thick-top">{get_val("H-PV_fixed", "NPV (EUR)", "&euro;", "{:,.0f}")}</td>
                <td class="font-bold border-thick-top">{get_val("H-PV_spot", "NPV (EUR)", "&euro;", "{:,.0f}")}</td>
                <td class="font-bold border-thick-top">{get_val("H-PV_zero", "NPV (EUR)", "&euro;", "{:,.0f}")}</td>
                <td class="font-bold border-thick-top">{get_val("H (Nur Haushalt)", "NPV (EUR)", "&euro;", "{:,.0f}")}</td>
            </tr>
            <tr>
                <th class="text-left">ROI</th>
                <td>{get_val("fixed", "ROI (%)", "%", "{:.1f}")}</td>
                <td>{get_val("spot", "ROI (%)", "%", "{:.1f}")}</td>
                <td>{get_val("zero", "ROI (%)", "%", "{:.1f}")}</td>
                <td>{get_val("H-PV_fixed", "ROI (%)", "%", "{:.1f}")}</td>
                <td>{get_val("H-PV_spot", "ROI (%)", "%", "{:.1f}")}</td>
                <td>{get_val("H-PV_zero", "ROI (%)", "%", "{:.1f}")}</td>
                <td>{get_val("H (Nur Haushalt)", "ROI (%)", "%", "{:.1f}")}</td>
            </tr>
            <tr>
                <th class="text-left font-bold">Avg Export Price</th>
                <td class="font-bold">{get_val("fixed", "Export Price (ct/kWh)", "ct/kWh", "{:.2f}")}</td>
                <td class="font-bold">{get_val("spot", "Export Price (ct/kWh)", "ct/kWh", "{:.2f}")}</td>
                <td class="font-bold">{get_val("zero", "Export Price (ct/kWh)", "ct/kWh", "{:.2f}")}</td>
                <td class="font-bold">{get_val("H-PV_fixed", "Export Price (ct/kWh)", "ct/kWh", "{:.2f}")}</td>
                <td class="font-bold">{get_val("H-PV_spot", "Export Price (ct/kWh)", "ct/kWh", "{:.2f}")}</td>
                <td class="font-bold">{get_val("H-PV_zero", "Export Price (ct/kWh)", "ct/kWh", "{:.2f}")}</td>
                <td class="font-bold">{get_val("H (Nur Haushalt)", "Export Price (ct/kWh)", "ct/kWh", "{:.2f}")}</td>
            </tr>
            <tr>
                <th class="text-left">Market Value Factor</th>
                <td>{get_val("fixed", "Market Value Factor (%)", "%", "{:.1f}")}</td>
                <td>{get_val("spot", "Market Value Factor (%)", "%", "{:.1f}")}</td>
                <td>{get_val("zero", "Market Value Factor (%)", "%", "{:.1f}")}</td>
                <td colspan="3">{get_val("H-PV_fixed", "Market Value Factor (%)", "%", "{:.1f}")}</td>
                <td>-</td>
            </tr>
            <tr>
                <th class="text-left">Self-consumption</th>
                <td>{get_val("fixed", "Self-Cons. (%)", "%", "{:.1f}")}</td>
                <td>{get_val("spot", "Self-Cons. (%)", "%", "{:.1f}")}</td>
                <td>{get_val("zero", "Self-Cons. (%)", "%", "{:.1f}")}</td>
                <td colspan="3">{get_val("H-PV_spot", "Self-Cons. (%)", "%", "{:.1f}")}</td>
                <td>{get_val("H (Nur Haushalt)", "Self-Cons. (%)", "%", "{:.1f}")}</td>
            </tr>
            <tr>
                <th class="text-left">Autarky</th>
                <td>{get_val("fixed", "Autarky (%)", "%", "{:.1f}")}</td>
                <td>{get_val("spot", "Autarky (%)", "%", "{:.1f}")}</td>
                <td>{get_val("zero", "Autarky (%)", "%", "{:.1f}")}</td>
                <td colspan="3">{get_val("H-PV_spot", "Autarky (%)", "%", "{:.1f}")}</td>
                <td>{get_val("H (Nur Haushalt)", "Autarky (%)", "%", "{:.1f}")}</td>
            </tr>
            <tr>
                <th class="text-left">Battery size</th>
                <td>{get_val("fixed", "Opt. Battery (kWh)", "kWh")}</td>
                <td>{get_val("spot", "Opt. Battery (kWh)", "kWh")}</td>
                <td>{get_val("zero", "Opt. Battery (kWh)", "kWh")}</td>
                <td colspan="3">-</td>
                <td>-</td>
            </tr>
            <tr>
                <th class="text-left">Battery cost</th>
                <td>{get_batt_cost("fixed")}</td>
                <td>{get_batt_cost("spot")}</td>
                <td>{get_batt_cost("zero")}</td>
                <td colspan="3">-</td>
                <td>-</td>
            </tr>
            <tr>
                <th class="text-left">Battery Cycles</th>
                <td>{get_val("fixed", "Cycles", "", "{:.1f}")}</td>
                <td>{get_val("spot", "Cycles", "", "{:.1f}")}</td>
                <td>{get_val("zero", "Cycles", "", "{:.1f}")}</td>
                <td colspan="3">-</td>
                <td>-</td>
            </tr>
            <tr>
                <th class="text-left">Imported Energy</th>
                <td>{get_val("fixed", "Import (MWh)", "MWh")}</td>
                <td>{get_val("spot", "Import (MWh)", "MWh")}</td>
                <td>{get_val("zero", "Import (MWh)", "MWh")}</td>
                <td colspan="3">{get_val("H-PV_spot", "Import (MWh)", "MWh")}</td>
                <td>{get_val("H (Nur Haushalt)", "Import (MWh)", "MWh")}</td>
            </tr>
            <tr>
                <th class="text-left">Exported Energy</th>
                <td>{get_val("fixed", "Export (MWh)", "MWh")}</td>
                <td>{get_val("spot", "Export (MWh)", "MWh")}</td>
                <td>{get_val("zero", "Export (MWh)", "MWh")}</td>
                <td colspan="3">{get_val("H-PV_spot", "Export (MWh)", "MWh")}</td>
                <td>{get_val("H (Nur Haushalt)", "Export (MWh)", "MWh")}</td>
            </tr>
            <tr>
                <th class="text-left">Generated Energy</th>
                <td colspan="6">{get_val("fixed", "Gen (MWh)", "MWh")}</td>
                <td>-</td>
            </tr>
        </tbody>
    </table>

    </body>
    </html>
    """

    outname = os.path.join(out_dir, "S_F_0_results.html")
    with open(outname, "w", encoding="utf-8") as f:
        f.write(html_content)
