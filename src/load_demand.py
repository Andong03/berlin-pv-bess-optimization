# src/load_demand.py

import pandas as pd
from demandlib import bdew


def load_demand_2025(
    annual_kwh: float = 3500.0,
    profile: str = "h0_dyn",
    tz: str = "Europe/Berlin",
) -> pd.DataFrame:
    """
    Returns hourly household load profile for 2025.
    Output column: load_kw (kW), DatetimeIndex (tz-aware).

    DST handling:
    - nonexistent="shift_forward" (spring forward)
    - ambiguous="NaT" (fall back duplicate hour -> NaT, then interpolate)
    """
    e_slp = bdew.ElecSlp(year=2025)

    p15 = e_slp.get_scaled_power_profiles({profile: annual_kwh}, conversion_factor=4)
    s15 = p15[profile]

    idx = pd.DatetimeIndex(s15.index)
    if idx.tz is None:
        idx = idx.tz_localize(tz, ambiguous="NaT", nonexistent="shift_forward")
    else:
        idx = idx.tz_convert(tz)

    s15.index = idx

    # drop ambiguous NaT timestamps (from fall DST) and fill smoothly
    s15 = s15[~s15.index.isna()].sort_index()

    # hourly average power (kW)
    load_hourly_kw = s15.resample("h").mean()

    # In case a single hour is missing after DST handling, fill it
    load_hourly_kw = load_hourly_kw.interpolate(limit=2)

    return pd.DataFrame({"load_kw": load_hourly_kw})


if __name__ == "__main__":
    import matplotlib.pyplot as plt

    demand = load_demand_2025()
    demand["load_kw"].plot()
    plt.show()

    demand.loc["2025-01-13":"2025-01-21", "load_kw"].plot()
    plt.show()
