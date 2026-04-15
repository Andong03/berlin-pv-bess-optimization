from test_functions import fetch_20_years_nrel


def main():
    # --- KONFIGURATION ---
    # Es ist ratsam, API-Keys über Umgebungsvariablen oder
    # eine separate Config-Datei zu laden.
    API_KEY = "GzHq3nXmHEeXaamkjMykc8ZZHPYZOn7ELIimbC6O"  # Hier deinen Key einfügen
    EMAIL = "zuehlke.adrian@gmail.com"

    # San Francisco (Headquarters/Kerngebiet)
    LATITUDE = 37.77
    LONGITUDE = -122.41

    print("🚀 Starte Download der NREL-Daten...")
    print(f"Standort: {LATITUDE}, {LONGITUDE}")

    try:
        # Funktionsaufruf
        data = fetch_20_years_nrel(API_KEY, EMAIL, LATITUDE, LONGITUDE)

        # Kurze Analyse des Ergebnisses
        print("\n--- Zusammenfassung ---")
        print(f"Datensatz erfolgreich erstellt.")
        print(f"Zeitraum: {data.index.min()} bis {data.index.max()}")
        print(f"Anzahl der Zeilen: {len(data)}")
        print(f"Spalten: {', '.join(data.columns)}")

    except Exception as e:
        import traceback

        print("❌ Vollständiger Fehlerbericht:")
        print(traceback.format_exc())


if __name__ == "__main__":
    main()
