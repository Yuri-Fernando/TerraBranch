from __future__ import annotations

import numpy as np
import xarray as xr


def _ratio(a: xr.DataArray, b: xr.DataArray) -> xr.DataArray:
    denominator = a + b
    return xr.where(np.abs(denominator) > np.finfo("float32").eps, (a - b) / denominator, np.nan)


def ndvi(b08: xr.DataArray, b04: xr.DataArray) -> xr.DataArray:
    return _ratio(b08, b04).assign_attrs(
        long_name="normalized difference vegetation index", units="1"
    )


def ndmi(b08: xr.DataArray, b11: xr.DataArray) -> xr.DataArray:
    return _ratio(b08, b11).assign_attrs(
        long_name="normalized difference moisture index", units="1"
    )


def nbr(b08: xr.DataArray, b12: xr.DataArray) -> xr.DataArray:
    return _ratio(b08, b12).assign_attrs(long_name="normalized burn ratio", units="1")


def ndwi(b03: xr.DataArray, b08: xr.DataArray) -> xr.DataArray:
    return _ratio(b03, b08).assign_attrs(long_name="normalized difference water index", units="1")


def evi(b08: xr.DataArray, b04: xr.DataArray, b02: xr.DataArray) -> xr.DataArray:
    denominator = b08 + 6 * b04 - 7.5 * b02 + 1
    value = xr.where(
        np.abs(denominator) > np.finfo("float32").eps, 2.5 * (b08 - b04) / denominator, np.nan
    )
    return value.assign_attrs(long_name="enhanced vegetation index", units="1")
