from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import geopandas as gpd
import numpy as np
import rasterio
import xarray as xr
from rasterio.transform import from_bounds

from terrabench.climate import anomalies, harmonize_era5
from terrabench.events import summarize_event
from terrabench.fire import enrich_fires, susceptibility
from terrabench.ingestion.samples import SP_BBOX, create_sample_inputs
from terrabench.provenance import build_provenance
from terrabench.quality import inspect_dataset
from terrabench.utils.io import ensure_dir, sha256, write_json


@dataclass(frozen=True)
class PipelineResult:
    output_dir: Path
    files: dict[str, Path]


def _write_cog(data: xr.DataArray, path: Path) -> None:
    lat = np.asarray(data.latitude.values)
    lon = np.asarray(data.longitude.values)
    values = np.asarray(data.values, dtype="float32")
    if lat[0] < lat[-1]:
        values = np.flipud(values)
    x_resolution = float(abs(lon[1] - lon[0])) if len(lon) > 1 else 0.1
    y_resolution = float(abs(lat[1] - lat[0])) if len(lat) > 1 else 0.1
    bounds = (
        float(lon.min() - x_resolution / 2),
        float(lat.min() - y_resolution / 2),
        float(lon.max() + x_resolution / 2),
        float(lat.max() + y_resolution / 2),
    )
    profile = {
        "driver": "COG",
        "height": values.shape[0],
        "width": values.shape[1],
        "count": 1,
        "dtype": "float32",
        "crs": "EPSG:4326",
        "transform": from_bounds(*bounds, width=values.shape[1], height=values.shape[0]),
        "nodata": np.nan,
        "compress": "DEFLATE",
        "overview_resampling": "average",
    }
    with rasterio.open(path, "w", **profile) as destination:
        destination.write(values, 1)
        destination.update_tags(
            status="experimental",
            description="Environmental Fire Susceptibility Index (experimental)",
        )


def run_fire_climate(
    root: Path,
    output_dir: Path,
    *,
    start: str = "2024-08-01",
    end: str = "2024-08-31",
    state: str = "SP",
    seed: int = 42,
) -> PipelineResult:
    if state.upper() != "SP":
        raise ValueError("the offline MVP fixture currently supports state=SP only")
    ensure_dir(output_dir)
    inputs = create_sample_inputs(root, seed=seed)
    with xr.open_dataset(inputs["climate"]) as source:
        raw_climate = source.sel(time=slice(start, end)).load()
    if raw_climate.sizes.get("time", 0) == 0:
        raise ValueError("requested interval does not overlap the sample (2024-08-01..31)")
    raw_fires = gpd.read_parquet(inputs["fires"])
    timestamps = raw_fires.timestamp.dt.tz_localize(None)
    raw_fires = raw_fires[
        (timestamps >= start) & (timestamps < (np.datetime64(end) + np.timedelta64(1, "D")))
    ]
    if raw_fires.empty:
        raise ValueError("requested interval contains no sample fire detections")

    climate = harmonize_era5(raw_climate)
    analysis = anomalies(climate)
    analysis_path = output_dir / "analysis.nc"
    analysis.to_netcdf(analysis_path, engine="scipy")

    fires = enrich_fires(raw_fires, analysis)
    fires_path = output_dir / "fires.parquet"
    fires.to_parquet(fires_path, index=False)

    risk = susceptibility(analysis)
    risk_path = output_dir / "fire_susceptibility.tif"
    _write_cog(risk, risk_path)

    event = summarize_event(
        fires,
        event_id="BR-SP-202408-001",
        bbox=SP_BBOX,
        start=start,
        end=end,
    )
    event_frame = gpd.GeoDataFrame(
        [event.model_dump(exclude={"bbox"})],
        geometry=[fires.geometry.union_all().convex_hull],
        crs="EPSG:4326",
    )
    events_path = output_dir / "events.geojson"
    event_frame.to_file(events_path, driver="GeoJSON")

    qc = inspect_dataset(analysis, analysis_path.name)
    qc_path = output_dir / "qc_report.json"
    write_json(qc_path, qc)

    provenance = build_provenance(
        command="terrabench analyze fire-climate",
        inputs=list(inputs.values()),
        source=[
            {"name": "ERA5-Land-shaped fixture", "kind": "synthetic", "observational_use": False},
            {"name": "FIRMS-shaped fixture", "kind": "synthetic", "observational_use": False},
        ],
        bbox=SP_BBOX,
        start=start,
        end=end,
        parameters={"state": state, "seed": seed, "resampling": "nearest for point/grid join"},
        transformations=[
            "subset time",
            "t2m K to degC",
            "total precipitation m to mm",
            "temporal climatology",
            "absolute and standardized anomaly",
            "nearest-neighbour fire/climate join",
            "experimental susceptibility normalization",
        ],
        seed=seed,
    )
    provenance_path = output_dir / "provenance.json"
    write_json(provenance_path, provenance)

    summary_path = output_dir / "summary.json"
    outputs = {
        "analysis": analysis_path,
        "fires": fires_path,
        "susceptibility": risk_path,
        "events": events_path,
        "qc": qc_path,
        "provenance": provenance_path,
    }
    write_json(
        summary_path,
        {
            "status": "ok" if qc.passed else "qc_failed",
            "scope": {"state": state, "start": start, "end": end, "bbox": SP_BBOX},
            "fire_count": len(fires),
            "important": "Bundled samples are deterministic synthetic fixtures, not observations.",
            "outputs": {
                name: {"path": str(path), "sha256": sha256(path)} for name, path in outputs.items()
            },
        },
    )
    outputs["summary"] = summary_path
    return PipelineResult(output_dir=output_dir, files=outputs)
