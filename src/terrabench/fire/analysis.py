from __future__ import annotations

import geopandas as gpd
import numpy as np
import pandas as pd
import xarray as xr


def enrich_fires(fires: gpd.GeoDataFrame, analysis: xr.Dataset) -> gpd.GeoDataFrame:
    required = {"timestamp", "latitude", "longitude", "frp"}
    missing = required - set(fires.columns)
    if missing:
        raise ValueError(f"fire table missing columns: {', '.join(sorted(missing))}")
    result = fires.copy()
    climate_time = pd.DatetimeIndex(analysis.time.values)
    mappings = {
        "temperature_anomaly_c": "t2m_anomaly",
        "temperature_anomaly_z": "t2m_anomaly_z",
        "precipitation_anomaly_z": "tp_anomaly_z",
        "soil_moisture_anomaly_z": "swvl1_anomaly_z",
    }
    collected: dict[str, list[float]] = {name: [] for name in mappings}
    for row in result.itertuples():
        timestamp = pd.Timestamp(row.timestamp).tz_localize(None).normalize()
        if timestamp < climate_time.min() or timestamp > climate_time.max():
            raise ValueError(f"fire timestamp outside climate coverage: {timestamp}")
        point = analysis.sel(
            time=np.datetime64(timestamp),
            latitude=float(row.latitude),
            longitude=float(row.longitude),
            method="nearest",
        )
        for output_name, variable in mappings.items():
            collected[output_name].append(float(point[variable].item()))
    for name, values in collected.items():
        result[name] = values
    return result


def susceptibility(analysis: xr.Dataset) -> xr.DataArray:
    """Experimental, unvalidated index with equal normalized weights."""
    temperature = analysis.t2m_anomaly_z.mean("time")
    precipitation_deficit = -analysis.tp_anomaly_z.mean("time")
    soil_deficit = -analysis.swvl1_anomaly_z.mean("time")
    # A mean standardized anomaly is nearly zero by construction, so retain the
    # hazardous tail as the demonstrator's spatial signal.
    temperature = analysis.t2m_anomaly_z.where(analysis.t2m_anomaly_z > 0).mean("time").fillna(0)
    precipitation_deficit = (
        (-analysis.tp_anomaly_z.where(analysis.tp_anomaly_z < 0)).mean("time").fillna(0)
    )
    soil_deficit = (
        (-analysis.swvl1_anomaly_z.where(analysis.swvl1_anomaly_z < 0)).mean("time").fillna(0)
    )
    raw = (temperature + precipitation_deficit + soil_deficit) / 3.0
    lower = raw.min()
    span = raw.max() - lower
    normalized = xr.where(span > 0, (raw - lower) / span, 0).astype("float32")
    return normalized.assign_attrs(
        long_name="Environmental Fire Susceptibility Index (experimental)",
        units="1",
        status="experimental; not validated for operational decisions",
        weights="temperature=1/3, precipitation_deficit=1/3, soil_moisture_deficit=1/3",
    )

