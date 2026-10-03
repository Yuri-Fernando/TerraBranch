from __future__ import annotations

import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
NOTEBOOK = ROOT / "notebooks" / "scientific_validation" / "terrabench_end_to_end.ipynb"


def markdown(source: str) -> dict[str, Any]:
    return {"cell_type": "markdown", "metadata": {}, "source": source.splitlines(keepends=True)}


def code(source: str) -> dict[str, Any]:
    return {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": source.splitlines(keepends=True),
    }


def main() -> None:
    template = json.loads(NOTEBOOK.read_text(encoding="utf-8"))
    template["cells"] = [
        markdown(
            """# Tutorial: TerraBench EarthLab — Climate × Fire End-to-End

**Audience:** Python developers, geospatial analysts, Earth-science researchers, and AI-evaluation engineers.

**Prerequisites:** Python 3.12, the project dependencies, and basic familiarity with pandas/xarray.

**Learning goals:** run the reproducible SP workflow; inspect NetCDF, GeoParquet, COG and GeoJSON; interpret climate/fire joins; and audit QC, provenance and benchmark results.

> The bundled inputs are deterministic synthetic fixtures, not observations. The susceptibility index is experimental and not suitable for operational decisions.
"""
        ),
        markdown(
            """## Outline

1. Establish a reproducible project context.
2. Execute the climate × fire pipeline and five-task benchmark.
3. Inspect climate anomalies and enriched fire detections.
4. Open the experimental COG and event product.
5. Audit QC, provenance, checksums and grader results.
6. Try a small validation exercise and review scientific pitfalls.
"""
        ),
        markdown(
            "## 1. Setup\n\nThe first cell discovers the repository root and defines a dedicated output directory. It does not depend on hidden notebook state."
        ),
        code(
            """from __future__ import annotations

import json
import sys
from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
import pandas as pd
import rasterio
import xarray as xr

ROOT = Path.cwd().resolve()
while not (ROOT / "pyproject.toml").exists() and ROOT != ROOT.parent:
    ROOT = ROOT.parent
if not (ROOT / "pyproject.toml").exists():
    raise RuntimeError("Run this notebook from inside the TerraBench repository")

sys.path.insert(0, str(ROOT / "src"))
OUTPUT = ROOT / "outputs" / "notebook-demo"
ROOT, OUTPUT
"""
        ),
        markdown(
            "## 2. Run the package workflow\n\nThe notebook delegates to the same tested functions used by the CLI and dashboard."
        ),
        code(
            """from terrabench.benchmark import run_suite
from terrabench.pipeline import run_fire_climate

pipeline_result = run_fire_climate(ROOT, OUTPUT)
grader_report = run_suite(ROOT / "benchmarks", "smoke", OUTPUT / "grader_report.json")

print(f"Products: {len(pipeline_result.files)}")
print(f"Benchmarks: {grader_report['score']:.0f}/{grader_report['max_score']}")
sorted(path.name for path in OUTPUT.iterdir())
"""
        ),
        markdown(
            "A successful run creates the scientific formats plus machine-readable audit reports. Five passed tasks produce a score of `500/500`."
        ),
        markdown(
            "## 3. Climate cube\n\nOpen the CF-labelled NetCDF and inspect dimensions, units and daily spatial-mean anomalies."
        ),
        code(
            """analysis = xr.open_dataset(OUTPUT / "analysis.nc")
display(analysis)

metadata = pd.DataFrame(
    {
        "variable": list(analysis.data_vars),
        "units": [analysis[name].attrs.get("units") for name in analysis.data_vars],
        "dimensions": [str(analysis[name].dims) for name in analysis.data_vars],
    }
)
display(metadata)
"""
        ),
        code(
            """daily = pd.DataFrame(
    {
        "temperature anomaly (degC)": analysis.t2m_anomaly.mean(("latitude", "longitude")).to_series(),
        "precipitation anomaly (z)": analysis.tp_anomaly_z.mean(("latitude", "longitude")).to_series(),
        "soil moisture anomaly (z)": analysis.swvl1_anomaly_z.mean(("latitude", "longitude")).to_series(),
    }
)
axes = daily.plot(subplots=True, figsize=(11, 7), sharex=True, grid=True)
axes[-1].set_xlabel("Date")
plt.suptitle("São Paulo sample — spatial-mean climate anomalies", y=1.01)
plt.tight_layout()
daily.describe().round(3)
"""
        ),
        markdown(
            "**Interpretation:** standardized precipitation and soil-moisture values are dimensionless. Temperature remains an absolute anomaly in degrees Celsius. The MVP baseline is the sample-period mean, not a production multi-year climatology."
        ),
        markdown(
            "## 4. Fire detections and climate join\n\nEach FIRMS-shaped point is enriched from the independently nearest latitude/longitude cell and nearest day."
        ),
        code(
            """fires = gpd.read_parquet(OUTPUT / "fires.parquet")
columns = [
    "fire_id", "timestamp", "confidence", "frp",
    "temperature_anomaly_c", "precipitation_anomaly_z", "soil_moisture_anomaly_z",
]
display(fires[columns].head())

fig, ax = plt.subplots(figsize=(8, 6))
points = ax.scatter(
    fires.longitude,
    fires.latitude,
    c=fires.temperature_anomaly_c,
    s=20 + fires.frp * 2,
    cmap="coolwarm",
    edgecolor="black",
    linewidth=0.4,
)
fig.colorbar(points, ax=ax, label="Temperature anomaly (degC)")
ax.set(title="FIRMS-shaped detections", xlabel="Longitude", ylabel="Latitude")
ax.grid(alpha=0.25)
plt.show()
"""
        ),
        markdown(
            "## 5. Experimental COG and event\n\nRasterio confirms the raster contract before rendering it. The warning is part of the product metadata, not only this narrative."
        ),
        code(
            """with rasterio.open(OUTPUT / "fire_susceptibility.tif") as src:
    risk = src.read(1, masked=True)
    raster_contract = {
        "driver": src.driver,
        "crs": str(src.crs),
        "bounds": tuple(src.bounds),
        "shape": src.shape,
        "tags": src.tags(),
    }

fig, ax = plt.subplots(figsize=(9, 5))
image = ax.imshow(risk, cmap="inferno", vmin=0, vmax=1)
fig.colorbar(image, ax=ax, label="Experimental susceptibility (0–1)")
ax.set_title("Environmental Fire Susceptibility Index — experimental")
ax.set_axis_off()
display(raster_contract)

events = gpd.read_file(OUTPUT / "events.geojson")
display(events.drop(columns="geometry"))
"""
        ),
        markdown(
            "## 6. Audit the run\n\nQC answers whether structural/scientific checks passed. Provenance answers where the inputs and transformations came from. The grader evaluates the benchmark tasks with task-specific tolerances."
        ),
        code(
            """def load_json(name: str) -> dict:
    return json.loads((OUTPUT / name).read_text(encoding="utf-8"))

summary = load_json("summary.json")
qc = load_json("qc_report.json")
provenance = load_json("provenance.json")
grader = load_json("grader_report.json")

display(pd.DataFrame(qc["checks"])[["name", "passed", "severity", "message"]])
display(pd.DataFrame(grader["results"])[["task_id", "passed", "score", "runtime_seconds"]])
print("Run ID:", provenance["run_id"])
print("Input checksums:", provenance["checksums"])
print("Output checksums recorded:", len(summary["outputs"]))
"""
        ),
        markdown(
            """## 7. Exercise

Identify the three days with the largest spatial-mean temperature anomaly. For those days, compare precipitation and soil-moisture anomalies. Do they all support a simple “hot means dry” interpretation?

The scaffold below deliberately leaves the final interpretation to the reader.
"""
        ),
        code(
            """# Answer scaffold
hottest = daily.nlargest(3, "temperature anomaly (degC)")
display(hottest)

# Suggested checks:
# 1. Are both hydroclimate anomaly columns negative on every selected day?
# 2. Would a multi-year baseline change the interpretation?
# 3. Do the fire timestamps overlap these dates?
"""
        ),
        markdown(
            """## 8. Pitfalls and extensions

- **Units:** never interpret ERA5 Kelvin as Celsius or precipitation metres as millimetres without an explicit conversion.
- **Baseline:** a 31-day sample mean is useful for a deterministic demo, not climate-normal attribution. Production work should use a declared multi-year reference period.
- **CRS/axis order:** GeoJSON coordinates are longitude/latitude; silent reversal can still produce plausible-looking but wrong maps.
- **Categorical rasters:** MapBiomas classes require nearest-neighbour resampling, never bilinear interpolation.
- **Index limitations:** the susceptibility raster is an unvalidated equal-weight indicator and not a forecast.

**Extension:** replace the generated fixture with provenance-tracked ERA5-Land and FIRMS downloads, then rerun the same downstream API and compare QC reports.
"""
        ),
    ]
    metadata = template.setdefault("metadata", {})
    metadata["kernelspec"] = {
        "display_name": "Python 3.12",
        "language": "python",
        "name": "python3",
    }
    metadata["language_info"] = {"name": "python", "version": "3.12"}
    NOTEBOOK.write_text(json.dumps(template, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Built {NOTEBOOK}")


if __name__ == "__main__":
    main()
