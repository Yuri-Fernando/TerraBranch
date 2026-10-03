# TerraBench dashboard and end-to-end notebook

The Streamlit app is an optional presentation layer over the same package and
artifacts used by the CLI. It does not contain a second implementation of the
science.

## Dashboard — local Python 3.12

```powershell
py -3.12 -m pip install -r requirements-dashboard.txt
.\run_dashboard.ps1
```

Open <http://localhost:8501>. The app reads `outputs/demo` by default. Its
sidebar can recreate the deterministic SP workflow and five-task benchmark.

## Dashboard — Docker

Start Docker Desktop, then run:

```powershell
docker compose -f docker-compose.dashboard.yml up --build
```

Generated artifacts remain in the host `outputs/` directory.

## End-to-end scientific notebook

```powershell
py -3.12 -m pip install -r requirements-notebook.txt
.\run_notebook.ps1
```

The launcher registers the `terrabench-py312` kernel and opens:

`notebooks/scientific_validation/terrabench_climate_fire_tutorial.ipynb`

The tutorial calls the package API, creates `outputs/notebook-demo/`, opens
NetCDF/GeoParquet/COG/GeoJSON, visualizes climate anomalies and fire detections,
and audits QC, provenance and grader output.

## Scientific boundary

All bundled observations are deterministic synthetic fixtures shaped like
ERA5-Land and FIRMS products. The susceptibility layer is experimental and
unvalidated; neither the app nor notebook is suitable for operational use.
