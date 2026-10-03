from __future__ import annotations

import xarray as xr

from terrabench.climate.core import consecutive_dry_days


def cdd(precipitation: xr.DataArray, threshold_mm: float = 1.0) -> int:
    """Stable project API; may delegate to xclim without exposing its API."""
    try:
        from xclim.indices import maximum_consecutive_dry_days
    except ImportError:
        return consecutive_dry_days(precipitation, threshold_mm)
    quantified = precipitation.copy()
    quantified.attrs["units"] = "mm/day"
    result = maximum_consecutive_dry_days(quantified, thresh=f"{threshold_mm} mm/day")
    return int(result.max().item())
