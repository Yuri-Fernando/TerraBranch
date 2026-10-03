import json
from pathlib import Path

import geopandas as gpd
import rasterio
import xarray as xr

from terrabench.pipeline import run_fire_climate


def test_pipeline_writes_scientific_outputs(tmp_path: Path) -> None:
    result = run_fire_climate(tmp_path, tmp_path / "outputs")
    assert set(result.files) == {
        "analysis",
        "fires",
        "susceptibility",
        "events",
        "qc",
        "provenance",
        "summary",
    }
    with xr.open_dataset(result.files["analysis"]) as analysis:
        assert analysis.attrs["Conventions"] == "CF-1.12"
        assert analysis.t2m_anomaly.attrs["units"] == "degC"
    fires = gpd.read_parquet(result.files["fires"])
    assert {"temperature_anomaly_c", "precipitation_anomaly_z"} <= set(fires.columns)
    with rasterio.open(result.files["susceptibility"]) as raster:
        assert raster.driver == "GTiff"  # COG is a constrained GeoTIFF on read.
        assert raster.crs.to_epsg() == 4326
        assert raster.tags()["status"] == "experimental"
    summary = json.loads(result.files["summary"].read_text(encoding="utf-8"))
    assert summary["status"] == "ok"
