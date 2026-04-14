import gridstatus
import pandas as pd
import matplotlib.pyplot as plt


def get_caiso_data(year, node_id):
    """Lädt LMP-Daten über gridstatus herunter."""
    iso = gridstatus.CAISO()
    start_date = f"{year}-01-01"
    end_date = f"{year + 1}-01-01"

    print(f"Lade Daten für {node_id} von {start_date} bis {end_date}...")

    df = iso.get_lmp(
        start=start_date, end=end_date, market="DAY_AHEAD_HOURLY", locations=[node_id]
    )

    # Sortieren nach Zeitstempel
    df = df.sort_values("Interval Start")
    return df


def plot_prices(df, node_id):
    """Erstellt ein Diagramm der Preisverläufe."""
    plt.figure(figsize=(12, 6))

    # Wir plotten den LMP über die Zeit
    plt.plot(
        df["Interval Start"],
        df["LMP"],
        label="LMP ($/MWh)",
        color="tab:blue",
        linewidth=0.5,
    )

    plt.title(f"Day-Ahead Preise (LMP) - {node_id}")
    plt.xlabel("Zeit")
    plt.ylabel("Preis ($/MWh)")
    plt.grid(True, alpha=0.3)
    plt.legend()
    plt.tight_layout()

    # Diagramm anzeigen
    plt.show()


def main():
    # Parameter
    target_year = 2025
    node = "DLAP_PGAE-APND"

    # 1. Daten holen
    df_prices = get_caiso_data(target_year, node)

    # 2. CSV Export
    output_file = f"caiso_prices_{node}_{target_year}.csv"
    df_prices.to_csv(output_file, index=False)
    print(f"Daten in {output_file} gespeichert.")

    # 3. Visualisierung aufrufen
    plot_prices(df_prices, node)


if __name__ == "__main__":
    main()
