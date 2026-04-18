import os


def create_config_table(config: dict, out_dir: str = "dashboard_files"):
    """
    Erstellt eine HTML-Datei mit der Systemkonfiguration.
    """
    os.makedirs(out_dir, exist_ok=True)

    # --- Daten für die Tabelle vorbereiten ---
    config_data = [
        ("Betrachtungsjahr", str(config.get("year", "N/A"))),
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

    config_rows_html = ""
    for k, v in config_data:
        config_rows_html += f"<tr><th class='text-left bg-gray'>{k}</th><td class='text-left'>{v}</td></tr>\n"

    # --- HTML Struktur ---
    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
    <meta charset="utf-8">
    <style>
        body {{ font-family: Arial, sans-serif; background-color: white; padding: 20px; }}
        table {{
            border-collapse: collapse;
            width: 100%;
            max-width: 600px;
            color: black;
            font-size: 14px;
        }}
        th, td {{
            border: 1px solid black;
            padding: 8px 12px;
            text-align: center;
        }}
        .bg-gray {{ background-color: #eaeaea; }}
        .text-left {{ text-align: left; }}
        .text-center {{ text-align: center; }}
        h2 {{ font-family: Arial, sans-serif; color: #333; }}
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
            {config_rows_html}
        </tbody>
    </table>

    </body>
    </html>
    """

    outname = os.path.join(out_dir, "System_Config.html")
    with open(outname, "w", encoding="utf-8") as f:
        f.write(html_content)
    print(f"Konfigurationstabelle gespeichert unter: {outname}")
