import matplotlib.pyplot as plt
import seaborn as sns
import numpy as np


def testing(results_dict, config):
    """
    Zeigt visuell und in Zahlen, wie stark der Netzanschluss (30kW Limit)
    für Arbitrage-Geschäfte genutzt wird.
    """
    # Wir schauen uns primär das 'spot' Szenario an, da hier Arbitrage passiert
    if "spot" not in results_dict:
        print("Kein 'spot' Szenario gefunden. Analyse übersprungen.")
        return

    df = results_dict["spot"]
    limit_kw = float(config.get("grid_power_limit_kw", 30.0))

    # Daten vorbereiten
    # Grid Net: Positiv = Import, Negativ = Export
    grid_net = df["grid_net"]
    prices = df["spotprice"]  # bzw. 'used_export_price'

    # --- PLOT SETUP ---
    sns.set_theme(style="whitegrid")
    fig, axs = plt.subplots(1, 2, figsize=(18, 7), dpi=100)
    fig.suptitle(
        f"Analyse der Netz-Auslastung (Limit: {limit_kw} kW)",
        fontsize=16,
        fontweight="bold",
    )

    # --- CHART 1: Jahresdauerlinie (Duration Curve) ---
    # Wir sortieren alle 8760 Stunden-Werte der Größe nach
    sorted_net = np.sort(grid_net.values)[::-1]  # Von Max Import zu Max Export
    x_axis = np.arange(len(sorted_net))

    # Bereich einfärben, der "am Limit" ist (99% des Limits)
    mask_limit_imp = sorted_net >= (limit_kw * 0.99)
    mask_limit_exp = sorted_net <= -(limit_kw * 0.99)

    # Plotten
    axs[0].plot(
        x_axis,
        sorted_net,
        color="#2c3e50",
        linewidth=2,
        label="Netzleistung (sortiert)",
    )

    # Limits einzeichnen
    axs[0].axhline(
        limit_kw, color="red", linestyle="--", alpha=0.5, label="Limit Import"
    )
    axs[0].axhline(
        -limit_kw, color="green", linestyle="--", alpha=0.5, label="Limit Export"
    )

    # Flächen füllen (Visualisierung der Arbitrage-Menge)
    axs[0].fill_between(
        x_axis,
        sorted_net,
        limit_kw * 0.99,
        where=mask_limit_imp,
        color="red",
        alpha=0.3,
        label="Vollast Import (Kaufen)",
    )
    axs[0].fill_between(
        x_axis,
        sorted_net,
        -limit_kw * 0.99,
        where=mask_limit_exp,
        color="green",
        alpha=0.3,
        label="Vollast Export (Verkaufen)",
    )

    axs[0].set_title("Jahresdauerlinie: Wie oft ist der Anschluss dicht?", fontsize=12)
    axs[0].set_ylabel("Netzleistung [kW] (+Bezug / -Einspeisung)")
    axs[0].set_xlabel("Stunden des Jahres (sortiert)")
    axs[0].legend()

    # --- CHART 2: Trading-Verhalten (Scatter: Preis vs. Leistung) ---
    # Zeigt: Bei welchem Preis ballert er 30 kW rein/raus?

    # Wir plotten nur jeden 10. Punkt, damit der Plot nicht zu voll wird (Performance)
    sc = axs[1].scatter(
        prices[::5], grid_net[::5], c=grid_net[::5], cmap="coolwarm_r", alpha=0.5, s=10
    )

    axs[1].axhline(0, color="black", linewidth=1)
    axs[1].axvline(0, color="black", linewidth=1)

    # Limits
    axs[1].axhline(limit_kw, color="red", linestyle="--", alpha=0.3)
    axs[1].axhline(-limit_kw, color="green", linestyle="--", alpha=0.3)

    axs[1].set_title("Trading-Strategie: Netzleistung vs. Spotpreis", fontsize=12)
    axs[1].set_xlabel("Spotpreis [EUR/kWh]")  # Achtung: Einheit checken (MWh oder kWh)
    axs[1].set_ylabel("Netzleistung [kW]")

    # Colorbar
    cbar = plt.colorbar(sc, ax=axs[1])
    cbar.set_label("Netto-Fluss [kW]")

    plt.tight_layout()
    plt.show()  # Oder fig.savefig(...)

    # --- KONSOLEN-OUTPUT (Die harten Fakten) ---
    hours_max_import = mask_limit_imp.sum()
    hours_max_export = mask_limit_exp.sum()
    total_hours = len(df)

    print("\n=== GRID UTILIZATION REPORT ===")
    print(f"Limit gesetzt auf: {limit_kw} kW")
    print(
        f"-> Stunden am Import-Limit (Kaufen): {hours_max_import} h ({hours_max_import/total_hours*100:.1f}%)"
    )
    print(
        f"-> Stunden am Export-Limit (Verkaufen): {hours_max_export} h ({hours_max_export/total_hours*100:.1f}%)"
    )
    print("------------------------------------------------")
    print(
        f"Das bedeutet: In {hours_max_import + hours_max_export} Stunden des Jahres nutzt"
    )
    print(f"der Algorithmus deinen Anschluss komplett aus, um Geld zu machen.")
