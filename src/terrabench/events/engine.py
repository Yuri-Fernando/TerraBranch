from __future__ import annotations

import geopandas as gpd

from terrabench.models import EnvironmentalEvent


def summarize_event(
    fires: gpd.GeoDataFrame,
    *,
    event_id: str,
    bbox: tuple[float, float, float, float],
    start: str,
    end: str,
) -> EnvironmentalEvent:
    if fires.empty:
        raise ValueError("cannot create an event without fire detections")
    return EnvironmentalEvent(
        event_id=event_id,
        start=start,
        end=end,
        bbox=bbox,
        temperature_anomaly_c=float(fires.temperature_anomaly_c.mean()),
        precipitation_anomaly_z=float(fires.precipitation_anomaly_z.mean()),
        soil_moisture_anomaly_z=float(fires.soil_moisture_anomaly_z.mean()),
        fire_count=len(fires),
        mean_frp=float(fires.frp.mean()),
        dominant_land_cover="not_available_in_sample",
    )
