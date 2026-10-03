from __future__ import annotations

import numpy as np
import xarray as xr


def _copy_with_units(array: xr.DataArray, values: xr.DataArray, units: str) -> xr.DataArray:
    result = values.copy()
    result.attrs = dict(array.attrs)
    result.attrs["units"] = units
    return result


def harmonize_era5(dataset: xr.Dataset) -> xr.Dataset:
    """Convert the small ERA5-Land surface subset to analysis units.

    Temperature is accepted as K or degC; total precipitation as m or mm.
    Unknown units are rejected instead of being guessed.
    """
    required = {"t2m", "tp", "swvl1"}
    missing = required - set(dataset.data_vars)
    if missing:
        raise ValueError(f"missing variables: {', '.join(sorted(missing))}")

    result = dataset.copy(deep=True)
    temp_units = dataset.t2m.attrs.get("units")
    if temp_units in {"K", "kelvin"}:
        result["t2m"] = _copy_with_units(dataset.t2m, dataset.t2m - 273.15, "degC")
    elif temp_units not in {"degC", "°C"}:
        raise ValueError(f"unsupported temperature units: {temp_units!r}")

    precipitation_units = dataset.tp.attrs.get("units")
    if precipitation_units == "m":
        result["tp"] = _copy_with_units(dataset.tp, dataset.tp * 1000.0, "mm")
    elif precipitation_units != "mm":
        raise ValueError(f"unsupported precipitation units: {precipitation_units!r}")

    soil_units = dataset.swvl1.attrs.get("units")
    if soil_units not in {"m3 m-3", "1"}:
        raise ValueError(f"unsupported soil-moisture units: {soil_units!r}")

    result.attrs.update(
        Conventions="CF-1.12",
        title="TerraBench harmonized climate sample",
        history="Converted t2m K to degC and tp m to mm when required",
    )
    return result


def anomalies(dataset: xr.Dataset) -> xr.Dataset:
    """Return absolute temperature and standardized hydroclimate anomalies."""
    output = xr.Dataset(coords=dataset.coords, attrs=dict(dataset.attrs))
    for variable in ("t2m", "tp", "swvl1"):
        values = dataset[variable]
        climatology = values.mean("time")
        absolute = values - climatology
        std = values.std("time")
        safe_std = xr.where(std > np.finfo("float32").eps, std, np.nan)
        output[f"{variable}_climatology"] = climatology
        output[f"{variable}_anomaly"] = absolute
        output[f"{variable}_anomaly_z"] = absolute / safe_std
        output[f"{variable}_climatology"].attrs["units"] = values.attrs.get("units", "1")
        output[f"{variable}_anomaly"].attrs["units"] = values.attrs.get("units", "1")
        output[f"{variable}_anomaly_z"].attrs["units"] = "1"
    output.attrs["analysis"] = "temporal-mean climatology and standardized anomalies"
    return output


def consecutive_dry_days(precipitation: xr.DataArray, threshold_mm: float = 1.0) -> int:
    dry = np.asarray(precipitation.values < threshold_mm, dtype=bool).ravel()
    longest = current = 0
    for is_dry in dry:
        current = current + 1 if is_dry else 0
        longest = max(longest, current)
    return longest
