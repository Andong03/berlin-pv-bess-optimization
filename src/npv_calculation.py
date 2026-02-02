import pandas as pd


def compute_npv_from_hourly_df(
    df: pd.DataFrame,  # needs: cost_baseline_eur, cost_with_pv_eur (hourly, one year)
    *,
    capex: float = 13000.0,
    opex_rate: float = 0.01,
    discount_rate: float = 0.0327,
    years: int = 20,
) -> dict:

    # annual totals (one representative year)
    annual_baseline_cost = float(df["cost_baseline_eur"].sum())
    annual_with_pv_cost = float(df["cost_with_pv_eur"].sum())

    annual_opex = capex * opex_rate

    # net savings per year (positive = PV saves money)
    annual_net_savings = annual_baseline_cost - (annual_with_pv_cost + annual_opex)

    # present value factor sum
    pv_factor_sum = sum(
        (1.0 / ((1.0 + discount_rate) ** t)) for t in range(1, years + 1)
    )

    # PV of baseline costs (for comparison)
    baseline_pv_costs = annual_baseline_cost * pv_factor_sum

    # PV of costs in PV case (grid cost + opex), excluding CAPEX
    pv_case_pv_costs = (annual_with_pv_cost + annual_opex) * pv_factor_sum

    # NPV from investor perspective: -CAPEX + PV(annual savings)
    npv = -capex + annual_net_savings * pv_factor_sum

    return {
        "npv_eur": npv,
        "baseline_pv_costs_eur": baseline_pv_costs,
        "pv_case_pv_costs_eur": pv_case_pv_costs,
        "annual_baseline_cost_eur": annual_baseline_cost,
        "annual_with_pv_cost_eur": annual_with_pv_cost,
        "annual_opex_eur": annual_opex,
        "annual_net_savings_eur": annual_net_savings,
        "years": years,
        "discount_rate": discount_rate,
    }
