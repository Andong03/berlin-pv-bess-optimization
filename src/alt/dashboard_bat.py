# src/dashboard.py  (add this function below your existing create_overview)

import os
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.dates as mdates


def create_battery_overview(df_all, config, kpi_dict):
    """
    Battery-specific dashboard (2x4 layout like the main dashboard).
    Saves to results/ with hardware_case + scenario in filename.

    Required df_all columns:
      spotprice, demand, generation
    Battery run should additionally have:
      grid_import, grid_export, batt_charge, batt_discharge, soc
    (If not present, plots fall back gracefully / show messages.)
    """

    df = df_all.copy()
    if not isinstance(df.index, pd.DatetimeIndex):
        df.index = pd.to_datetime(df.index)

    # ---------- helpers ----------
    def _safe(s: str) -> str:
        s = str(s)
        for ch in [" ", "/", "\\", ":", ";", ",", "|"]:
            s = s.replace(ch, "_")
        return s

    def _soc_pct(series_soc: pd.Series) -> pd.Series:
        E = float(config.get("batt_E_max_kwh", 0.0))
        if E <= 0:
            return series_soc * 0.0
        return (series_soc / E) * 100.0

    # ---------- identify names ----------
    hardware_case = config.get("hardware_case", "H")
    scenario_name = config.get("scenario", config.get("scenario_name", "Scenario"))

    # ---------- baseline without battery (pure accounting) ----------
    # grid_import_no_batt = max(demand - generation, 0)
    net = df["demand"] - df["generation"]
    df["grid_import_no_batt"] = np.maximum(net, 0.0)
    df["grid_export_no_batt"] = np.maximum(-net, 0.0)

    # with-battery series (if available)
    has_batt_cols = all(
        c in df.columns
        for c in ["grid_import", "grid_export", "batt_charge", "batt_discharge", "soc"]
    )

    # ---------- figure ----------
    fig, axs = plt.subplots(2, 4, figsize=(24, 13), dpi=100)
    fig.suptitle(
        f"Battery Overview: {hardware_case} | {scenario_name}",
        fontsize=20,
        fontweight="bold",
        y=0.98,
    )

    # ==========================================================================
    # ROW 1, COL 0: Monthly import without vs with battery
    # ==========================================================================
    ax0 = axs[0, 0]
    monthly_no = df["grid_import_no_batt"].resample("ME").sum()

    if has_batt_cols:
        monthly_yes = df["grid_import"].resample("ME").sum()
        months = monthly_no.index.strftime("%b")
        x = np.arange(len(months))
        w = 0.4
        ax0.bar(
            x - w / 2,
            monthly_no.values,
            width=w,
            alpha=0.7,
            label="Import ohne Batterie",
        )
        ax0.bar(
            x + w / 2,
            monthly_yes.values,
            width=w,
            alpha=0.7,
            label="Import mit Batterie",
        )
        ax0.set_xticks(x)
        ax0.set_xticklabels(months, rotation=45, ha="right", fontsize=9)
        ax0.set_ylabel("Energie [kWh]", fontsize=10)
        ax0.set_title("Monatlicher Netzbezug", pad=15, fontsize=12)
        ax0.grid(axis="y", linestyle="--", alpha=0.5)
        ax0.legend(fontsize=9, loc="upper right")
    else:
        ax0.text(0.5, 0.5, "Keine Batterie-Spalten in df_all", ha="center", va="center")
        ax0.set_title("Monatlicher Netzbezug", pad=15, fontsize=12)
        ax0.axis("off")

    # ==========================================================================
    # ROW 1, COL 1: SoC % on Feb 3 (24h curve)
    # ==========================================================================
    ax1 = axs[0, 1]
    ax1.set_title("SoC am 3. Februar", pad=15, fontsize=12)

    if has_batt_cols:
        mask_feb3 = (df.index.month == 2) & (df.index.day == 3)
        df_feb3 = df.loc[mask_feb3]

        if df_feb3.empty:
            ax1.text(0.5, 0.5, "Kein 3. Februar im Datensatz", ha="center", va="center")
            ax1.axis("off")
        else:
            # take first year/day occurrence (in case multiple years exist)
            first_date = df_feb3.index.normalize().min()
            df_day = df.loc[first_date : first_date + pd.Timedelta(hours=23)]
            soc_pct = _soc_pct(df_day["soc"])

            ax1.plot(df_day.index, soc_pct, linewidth=2)
            ax1.set_ylabel("SoC [%]", fontsize=10)
            ax1.grid(True, linestyle=":", alpha=0.5)
            ax1.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
            plt.setp(ax1.get_xticklabels(), rotation=45, ha="right", fontsize=9)
            ax1.set_ylim(0, 100)
    else:
        ax1.text(0.5, 0.5, "Keine Batterie-Spalten in df_all", ha="center", va="center")
        ax1.axis("off")

    # ==========================================================================
    # ROW 1, COL 2: SoC % in ISO week 10
    # ==========================================================================
    ax2 = axs[0, 2]
    ax2.set_title("SoC in Kalenderwoche 10", pad=15, fontsize=12)

    if has_batt_cols:
        week = 10
        mask_w10 = df.index.isocalendar().week == week
        df_w = df.loc[mask_w10]

        if df_w.empty:
            ax2.text(0.5, 0.5, "Keine Daten für KW 10", ha="center", va="center")
            ax2.axis("off")
        else:
            soc_pct = _soc_pct(df_w["soc"])
            ax2.plot(df_w.index, soc_pct, linewidth=2)
            ax2.set_ylabel("SoC [%]", fontsize=10)
            ax2.grid(True, linestyle=":", alpha=0.5)
            ax2.xaxis.set_major_formatter(mdates.DateFormatter("%d.%m"))
            plt.setp(ax2.get_xticklabels(), rotation=45, ha="right", fontsize=9)
            ax2.set_ylim(0, 100)
    else:
        ax2.text(0.5, 0.5, "Keine Batterie-Spalten in df_all", ha="center", va="center")
        ax2.axis("off")

    # ==========================================================================
    # ROW 1, COL 3: Config table (battery-focused)
    # ==========================================================================
    ax_conf = axs[0, 3]
    ax_conf.axis("off")
    ax_conf.set_title("Configuration (Battery)", pad=15, fontsize=12)

    batt_keys = [
        "hardware_case",
        "scenario",
        "batt_E_max_kwh",
        "batt_P_ch_max_kw",
        "batt_P_dis_max_kw",
        "batt_eta_ch",
        "batt_eta_dis",
        "batt_soc0_kwh",
        "batt_enforce_cycle",
        "batt_deg_cost_eur_per_kwh_throughput",
    ]
    conf_data = []
    for k in batt_keys:
        if k in config:
            v = config[k]
            val_str = f"{v:.4f}" if isinstance(v, float) else str(v)
            conf_data.append([k, val_str])

    if conf_data:
        tbl = ax_conf.table(
            cellText=conf_data,
            colLabels=["Parameter", "Wert"],
            loc="center",
            cellLoc="left",
            bbox=[0.05, 0.05, 0.95, 0.9],
        )
        tbl.auto_set_font_size(False)
        tbl.set_fontsize(9)
        for cell in tbl._cells.values():
            cell.set_alpha(0)

    # ==========================================================================
    # ROW 2: three additional useful battery analytics
    #   Col 0: Monthly export without vs with battery
    #   Col 1: Monthly peak import (max hourly import) without vs with battery
    #   Col 2: Monthly battery throughput (charge+discharge) and equivalent cycles
    # ==========================================================================
    # ROW 2, COL 0: Monthly export comparison
    ax3 = axs[1, 0]
    ax3.set_title("Monatliche Einspeisung", pad=15, fontsize=12)

    monthly_exp_no = df["grid_export_no_batt"].resample("ME").sum()
    if has_batt_cols:
        monthly_exp_yes = df["grid_export"].resample("ME").sum()
        months = monthly_exp_no.index.strftime("%b")
        x = np.arange(len(months))
        w = 0.4
        ax3.bar(
            x - w / 2,
            monthly_exp_no.values,
            width=w,
            alpha=0.7,
            label="Export ohne Batterie",
        )
        ax3.bar(
            x + w / 2,
            monthly_exp_yes.values,
            width=w,
            alpha=0.7,
            label="Export mit Batterie",
        )
        ax3.set_xticks(x)
        ax3.set_xticklabels(months, rotation=45, ha="right", fontsize=9)
        ax3.set_ylabel("Energie [kWh]", fontsize=10)
        ax3.grid(axis="y", linestyle="--", alpha=0.5)
        ax3.legend(fontsize=9, loc="upper right")
    else:
        ax3.text(0.5, 0.5, "Keine Batterie-Spalten in df_all", ha="center", va="center")
        ax3.axis("off")

    # ROW 2, COL 1: Monthly peak import (max)
    ax4 = axs[1, 1]
    ax4.set_title("Monatlicher Peak Netzbezug", pad=15, fontsize=12)

    peak_no = df["grid_import_no_batt"].resample("ME").max()
    if has_batt_cols:
        peak_yes = df["grid_import"].resample("ME").max()
        months = peak_no.index.strftime("%b")
        x = np.arange(len(months))
        w = 0.4
        ax4.bar(
            x - w / 2, peak_no.values, width=w, alpha=0.7, label="Peak ohne Batterie"
        )
        ax4.bar(
            x + w / 2, peak_yes.values, width=w, alpha=0.7, label="Peak mit Batterie"
        )
        ax4.set_xticks(x)
        ax4.set_xticklabels(months, rotation=45, ha="right", fontsize=9)
        ax4.set_ylabel("Leistung [kW]", fontsize=10)
        ax4.grid(axis="y", linestyle="--", alpha=0.5)
        ax4.legend(fontsize=9, loc="upper right")
    else:
        ax4.text(0.5, 0.5, "Keine Batterie-Spalten in df_all", ha="center", va="center")
        ax4.axis("off")

    # ROW 2, COL 2: Monthly throughput + eq cycles
    ax5 = axs[1, 2]
    ax5.set_title("Batterie-Throughput & Zyklen", pad=15, fontsize=12)

    if has_batt_cols:
        monthly_throughput = (
            (df["batt_charge"] + df["batt_discharge"]).resample("ME").sum()
        )  # kWh
        months = monthly_throughput.index.strftime("%b")
        ax5.bar(
            months,
            monthly_throughput.values,
            alpha=0.7,
            label="Throughput (ch+dis) [kWh]",
        )
        ax5.set_ylabel("Energie [kWh]", fontsize=10)
        ax5.tick_params(axis="x", labelsize=9, rotation=45)
        ax5.grid(axis="y", linestyle="--", alpha=0.5)

        # cycles on second axis: throughput / (2*E_max)
        E = float(config.get("batt_E_max_kwh", 0.0))
        if E > 0:
            eq_cycles = monthly_throughput / (2.0 * E)
            ax5b = ax5.twinx()
            ax5b.plot(
                months,
                eq_cycles.values,
                marker="o",
                linewidth=2,
                label="Eq. full cycles",
            )
            ax5b.set_ylabel("Zyklen [-]", fontsize=10)
    else:
        ax5.text(0.5, 0.5, "Keine Batterie-Spalten in df_all", ha="center", va="center")
        ax5.axis("off")

    # --- ROW 2, COL 3: KPI table (short + extended) ---
    ax_kpi = axs[1, 3]
    ax_kpi.axis("off")
    ax_kpi.set_title("Battery KPIs", pad=15, fontsize=12)

    if has_batt_cols:
        E = float(config.get("batt_E_max_kwh", 0.0))
        soc_pct = _soc_pct(df["soc"])  # already [%]

        imp0 = df["grid_import_no_batt"].sum()
        imp1 = df["grid_import"].sum()
        exp0 = df["grid_export_no_batt"].sum()
        exp1 = df["grid_export"].sum()

        peak0 = df["grid_import_no_batt"].max()
        peak1 = df["grid_import"].max()

        throughput = (df["batt_charge"] + df["batt_discharge"]).sum()
        cycles = (throughput / (2.0 * E)) if E > 0 else np.nan

        # pull finance results if present (from kpi_dict if you pass it, else from df attrs)
        # simplest: expect kpi_dict in outer scope; if not, just show "-"
        npv_fixed = (
            kpi_dict.get("NPV Fixed (EUR)", "-") if "kpi_dict" in locals() else "-"
        )
        roi_fixed = (
            kpi_dict.get("ROI Fixed (%)", "-") if "kpi_dict" in locals() else "-"
        )

        rows = [
            ("Import Reduktion [kWh]", f"{(imp0 - imp1):,.0f}"),
            (
                "Import Reduktion [%]",
                f"{(1 - imp1/imp0)*100:.1f} %" if imp0 > 0 else "-",
            ),
            ("Export Reduktion [kWh]", f"{(exp0 - exp1):,.0f}"),
            ("Peak Reduktion [kW]", f"{(peak0 - peak1):.2f}"),
            ("SoC min/max [%]", f"{soc_pct.min():.1f} / {soc_pct.max():.1f}"),
            ("Throughput [kWh]", f"{throughput:,.0f}"),
            ("Eq. full cycles [-]", f"{cycles:.1f}" if np.isfinite(cycles) else "-"),
            (
                "NPV Fixed [€]",
                (
                    f"{npv_fixed:,.0f}"
                    if isinstance(npv_fixed, (int, float))
                    else str(npv_fixed)
                ),
            ),
            (
                "ROI Fixed [%]",
                (
                    f"{roi_fixed:.1f} %"
                    if isinstance(roi_fixed, (int, float))
                    else str(roi_fixed)
                ),
            ),
        ]
    else:
        rows = [("-", "Keine Batterie-Spalten")]

    tbl = ax_kpi.table(
        cellText=[[a, b] for a, b in rows],
        colLabels=["Metric", "Value"],
        loc="center",
        cellLoc="center",
        bbox=[0.05, 0.1, 0.95, 0.8],
    )
    tbl.auto_set_font_size(False)
    tbl.set_fontsize(10)
    tbl.auto_set_column_width(col=[0, 1])

    # small styling loop only
    for (r, c), cell in tbl.get_celld().items():
        if r == 0:
            cell.set_text_props(weight="bold")
            cell.set_facecolor("#e0e0e0")
        cell.set_edgecolor("black")
        cell.set_linewidth(0.5)

    # --- save (unchanged) ---
    plt.subplots_adjust(
        left=0.05, right=0.95, top=0.92, bottom=0.08, wspace=0.3, hspace=0.45
    )
    os.makedirs("results", exist_ok=True)
    outpath = os.path.join(
        "results",
        f"dashboard_battery_{_safe(hardware_case)}__{_safe(scenario_name)}.png",
    )
    fig.savefig(outpath, dpi=200, bbox_inches="tight")
    plt.close(fig)
