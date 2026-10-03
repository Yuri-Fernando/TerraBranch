from __future__ import annotations

from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import xarray as xr
from shapely.geometry import Point

from terrabench.utils.io import ensure_dir

SP_BBOX = (-53.2, -25.4, -44.1, -19.8)


def create_sample_inputs(root: Path, seed: int = 42, force: bool = False) -> dict[str, Path]:
    """Create a tiny deterministic, source-shaped fixture for offline execution.

    Values are synthetic and must not be represented as observations. Metadata preserves
    the ERA5-Land/FIRMS field conventions used by the production connectors.
    """
    raw = ensure_dir(root / "data" / "samples")
    climate_path = raw / "era5_land_sp_sample.nc"
    fires_path = raw / "firms_sp_sample.parquet"
    if climate_path.exists() and fires_path.exists() and not force:
        return {"climate": climate_path, "fires": fires_path}

    rng = np.random.default_rng(seed)
    time = pd.date_range("2024-08-01", periods=31, freq="D")
    latitude = np.linspace(-25.0, -20.0, 6, dtype="float32")
    longitude = np.linspace(-52.5, -44.5, 9, dtype="float32")
    shape = (len(time), len(latitude), len(longitude))
    day = np.arange(len(time), dtype="float32")[:, None, None]
    spatial = (latitude[None, :, None] + 22.5) * 0.25 + (longitude[None, None, :] + 48.5) * 0.08
    heat = 296.0 + 4.5 * np.sin(day / 5.5) + spatial + rng.normal(0, 0.55, shape)
    rainfall = np.maximum(0, rng.gamma(0.7, 0.0015, shape) - 0.00045)
    rainfall[12:20] *= 0.05
    soil = np.clip(0.32 - day * 0.003 + rainfall * 8 + rng.normal(0, 0.01, shape), 0.08, 0.5)
    climate = xr.Dataset(
        {
            "t2m": (
                ("time", "latitude", "longitude"),
                heat.astype("float32"),
                {"units": "K", "standard_name": "air_temperature"},
            ),
            "tp": (
                ("time", "latitude", "longitude"),
                rainfall.astype("float32"),
                {
                    "units": "m",
                    "standard_name": "precipitation_amount",
                    "cell_methods": "time: sum",
                },
            ),
            "swvl1": (
                ("time", "latitude", "longitude"),
                soil.astype("float32"),
                {"units": "m3 m-3", "long_name": "volumetric soil water layer 1"},
            ),
        },
        coords={"time": time, "latitude": latitude, "longitude": longitude},
        attrs={
            "title": "Synthetic ERA5-Land-shaped fixture for TerraBench tests",
            "source": "synthetic; no observational use",
            "Conventions": "CF-1.12",
        },
    )
    climate.latitude.attrs.update(units="degrees_north", standard_name="latitude")
    climate.longitude.attrs.update(units="degrees_east", standard_name="longitude")
    climate.time.attrs["standard_name"] = "time"
    climate.to_netcdf(climate_path, engine="scipy")

    fire_days = np.array([13, 14, 15, 15, 16, 17, 18, 18, 19, 20, 23, 27])
    frame = pd.DataFrame(
        {
            "fire_id": [f"SP-VIIRS-{index:03d}" for index in range(len(fire_days))],
            "timestamp": time[fire_days]
            + pd.to_timedelta(rng.integers(10, 22, len(fire_days)), unit="h"),
            "latitude": rng.uniform(-24.5, -20.4, len(fire_days)),
            "longitude": rng.uniform(-51.8, -45.0, len(fire_days)),
            "sensor": "VIIRS",
            "confidence": rng.choice(["nominal", "high"], len(fire_days)),
            "frp": rng.uniform(8, 75, len(fire_days)).round(2),
            "day_night": rng.choice(["D", "N"], len(fire_days)),
        }
    )
    fires = gpd.GeoDataFrame(
        frame,
        geometry=[Point(xy) for xy in zip(frame.longitude, frame.latitude, strict=True)],
        crs="EPSG:4326",
    )
    fires.to_parquet(fires_path, index=False)
    return {"climate": climate_path, "fires": fires_path}
