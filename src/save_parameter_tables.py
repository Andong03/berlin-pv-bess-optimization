import os
import pandas as pd


def save_optimized_parameters_table(
    summary_df: pd.DataFrame, config: dict, out_dir: str = "results"
):
    """
    Erstellt die finale Tabelle als HTML mit echtem Colspan/Rowspan.
    Optimiert für Word-Export und professionelle Darstellung.
    """
    os.makedirs(out_dir, exist_ok=True)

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

    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
    <meta charset="utf-8">
    <style>
        body {{ font-family: Arial, sans-serif; background-color: white; }}
        table {{
            border-collapse: collapse;
            width: 100%;
            max-width: 1300px;
            color: black;
            font-size: 14px;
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
                <th class="text-left font-bold border-thick-top">Battery size</th>
                <td class="font-bold border-thick-top">{get_val("fixed", "Opt. Battery (kWh)", "kWh")}</td>
                <td class="font-bold border-thick-top">{get_val("spot", "Opt. Battery (kWh)", "kWh")}</td>
                <td class="font-bold border-thick-top">{get_val("zero", "Opt. Battery (kWh)", "kWh")}</td>
                <td colspan="3" class="border-thick-top">-</td>
                <td class="border-thick-top">-</td>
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
                <th class="text-left font-bold">NPV</th>
                <td class="font-bold">{get_val("fixed", "NPV (EUR)", "&euro;", "{:,.0f}")}</td>
                <td class="font-bold">{get_val("spot", "NPV (EUR)", "&euro;", "{:,.0f}")}</td>
                <td class="font-bold">{get_val("zero", "NPV (EUR)", "&euro;", "{:,.0f}")}</td>
                <td class="font-bold">{get_val("H-PV_fixed", "NPV (EUR)", "&euro;", "{:,.0f}")}</td>
                <td class="font-bold">{get_val("H-PV_spot", "NPV (EUR)", "&euro;", "{:,.0f}")}</td>
                <td class="font-bold">{get_val("H-PV_zero", "NPV (EUR)", "&euro;", "{:,.0f}")}</td>
                <td class="font-bold">{get_val("H (Nur Haushalt)", "NPV (EUR)", "&euro;", "{:,.0f}")}</td>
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
                <th class="text-left">Battery Cycles</th>
                <td>{get_val("fixed", "Cycles", "", "{:.1f}")}</td>
                <td>{get_val("spot", "Cycles", "", "{:.1f}")}</td>
                <td>{get_val("zero", "Cycles", "", "{:.1f}")}</td>
                <td colspan="3">-</td>
                <td>-</td>
            </tr>
        </tbody>
    </table>

    </body>
    </html>
    """

    outname = os.path.join(out_dir, "Optimized_Parameters.html")
    with open(outname, "w", encoding="utf-8") as f:
        f.write(html_content)


def save_configuration_table(config: dict, out_dir: str = "results"):
    os.makedirs(out_dir, exist_ok=True)

    data = [
        ("Szenario Name", config.get("scenario_name", "Base")),
        ("Standort", "Berlin"),
        ("Jahresstrombedarf", f"{config.get('annual_kwh', 0):.0f} kWh"),
        ("PV Anlagenleistung (DC)", f"{config.get('dc_kwp', 0):.1f} kWp"),
        (
            "PV Neigung / Azimut",
            f"{config.get('tilt_deg', 0)}&deg; / {config.get('azimuth_deg', 0)}&deg;",
        ),
        ("Investitionskosten PV", f"{config.get('capex_eur', 0):,.0f} &euro;"),
        (
            "Spezifische Batteriekosten",
            f"{config.get('batt_capex_per_kwh', 500):.0f} &euro;/kWh",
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

    rows_html = ""
    for k, v in data:
        rows_html += (
            f"<tr><th class='text-left'>{k}</th><td class='text-left'>{v}</td></tr>\n"
        )

    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
    <meta charset="utf-8">
    <style>
        body {{ font-family: Arial, sans-serif; }}
        table {{ border-collapse: collapse; width: 100%; max-width: 600px; color: black; font-size: 14px; }}
        th, td {{ border: 1px solid black; padding: 8px 12px; }}
        .bg-gray {{ background-color: #eaeaea; }}
        .text-left {{ text-align: left; }}
    </style>
    </head>
    <body>
    <table>
        <thead>
            <tr>
                <th class="bg-gray text-center">Parameter</th>
                <th class="bg-gray text-center">Verwendeter Wert</th>
            </tr>
        </thead>
        <tbody>
            {rows_html}
        </tbody>
    </table>
    </body>
    </html>
    """

    outname = os.path.join(out_dir, "Fixed_Configuration.html")
    with open(outname, "w", encoding="utf-8") as f:
        f.write(html_content)
