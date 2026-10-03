from __future__ import annotations

import json
from pathlib import Path

import geopandas as gpd
import pandas as pd
import rasterio
import streamlit as st
import xarray as xr

from terrabench.benchmark import run_suite
from terrabench.pipeline import run_fire_climate

ROOT = Path(__file__).resolve().parents[1]


def read_json(path: Path) -> dict[str, object]:
    return json.loads(path.read_text(encoding="utf-8"))


def required_outputs(directory: Path) -> list[Path]:
    names = [
        "analysis.nc",
        "fires.parquet",
        "fire_susceptibility.tif",
        "events.geojson",
        "qc_report.json",
        "provenance.json",
        "summary.json",
        "grader_report.json",
    ]
    return [directory / name for name in names]


def generate_demo(directory: Path) -> None:
    run_fire_climate(ROOT, directory)
    run_suite(ROOT / "benchmarks", "smoke", directory / "grader_report.json")


@st.cache_data(show_spinner=False)
def load_products(directory_text: str) -> dict[str, object]:
    directory = Path(directory_text)
    with xr.open_dataset(directory / "analysis.nc") as source:
        analysis = source.load()
    fires = gpd.read_parquet(directory / "fires.parquet")
    events = gpd.read_file(directory / "events.geojson")
    with rasterio.open(directory / "fire_susceptibility.tif") as source:
        risk = source.read(1, masked=True).filled(float("nan"))
        risk_metadata = {
            "driver": source.driver,
            "crs": str(source.crs),
            "bounds": tuple(source.bounds),
            "shape": source.shape,
            "tags": source.tags(),
        }
    return {
        "analysis": analysis,
        "fires": fires,
        "events": events,
        "risk": risk,
        "risk_metadata": risk_metadata,
        "summary": read_json(directory / "summary.json"),
        "qc": read_json(directory / "qc_report.json"),
        "provenance": read_json(directory / "provenance.json"),
        "grader": read_json(directory / "grader_report.json"),
    }


def main() -> None:
    st.set_page_config(page_title="TerraBench EarthLab", page_icon="🌎", layout="wide")
    st.title("TerraBench EarthLab")
    st.caption("Climate × fire scientific workflow, quality control and AI benchmarks")

    with st.sidebar:
        st.header("Run")
        output_text = st.text_input("Output directory", "outputs/demo")
        output_dir = (
            (ROOT / output_text).resolve()
            if not Path(output_text).is_absolute()
            else Path(output_text)
        )
        if st.button("Generate deterministic demo", type="primary", use_container_width=True):
            with st.spinner("Running climate × fire pipeline and five benchmarks..."):
                generate_demo(output_dir)
                load_products.clear()
            st.success("Demo generated")
        st.info("Bundled data are deterministic synthetic fixtures, not observations.")

    missing = [path for path in required_outputs(output_dir) if not path.exists()]
    if missing:
        st.warning("Generate the demo first. Missing: " + ", ".join(path.name for path in missing))
        st.stop()

    products = load_products(str(output_dir))
    analysis = products["analysis"]
    fires = products["fires"]
    grader = products["grader"]
    qc = products["qc"]
    summary = products["summary"]
    assert isinstance(analysis, xr.Dataset)
    assert isinstance(fires, gpd.GeoDataFrame)
    assert isinstance(grader, dict)
    assert isinstance(qc, dict)
    assert isinstance(summary, dict)

    score = float(grader["score"])
    max_score = float(grader["max_score"])
    columns = st.columns(4)
    columns[0].metric("Fire detections", int(summary["fire_count"]))
    columns[1].metric("QC", "PASS" if qc["passed"] else "FAIL")
    columns[2].metric("Benchmark score", f"{score:.0f}/{max_score:.0f}")
    columns[3].metric("CF conventions", analysis.attrs.get("Conventions", "unknown"))

    overview, climate_tab, fires_tab, risk_tab, audit_tab = st.tabs(
        ["Overview", "Climate", "Fire detections", "Experimental index", "Audit"]
    )

    with overview:
        st.subheader("Workflow scope")
        st.json(summary["scope"])
        st.subheader("Environmental event")
        event_table = products["events"]
        assert isinstance(event_table, gpd.GeoDataFrame)
        st.dataframe(
            event_table.drop(columns="geometry"), use_container_width=True, hide_index=True
        )
        st.subheader("Benchmark tasks")
        results = pd.DataFrame(grader["results"])
        st.dataframe(
            results[["task_id", "passed", "score", "runtime_seconds"]],
            use_container_width=True,
            hide_index=True,
        )

    with climate_tab:
        st.subheader("Spatial-mean daily anomalies")
        variable = st.selectbox(
            "Variable",
            ["t2m_anomaly", "tp_anomaly_z", "swvl1_anomaly_z"],
            format_func={
                "t2m_anomaly": "Temperature anomaly (°C)",
                "tp_anomaly_z": "Precipitation anomaly (z-score)",
                "swvl1_anomaly_z": "Soil moisture anomaly (z-score)",
            }.get,
        )
        series = analysis[variable].mean(("latitude", "longitude")).to_series()
        st.line_chart(series, x_label="Date", y_label=analysis[variable].attrs.get("units", "1"))
        st.caption(
            "The MVP baseline is the temporal mean of the selected sample period; "
            "production analysis should use an explicit multi-year climatology."
        )

    with fires_tab:
        st.subheader("FIRMS-shaped detections")
        st.map(fires, latitude="latitude", longitude="longitude", size="frp")
        visible = [
            "fire_id",
            "timestamp",
            "sensor",
            "confidence",
            "frp",
            "temperature_anomaly_c",
            "precipitation_anomaly_z",
            "soil_moisture_anomaly_z",
        ]
        st.dataframe(fires[visible], use_container_width=True, hide_index=True)

    with risk_tab:
        st.subheader("Environmental Fire Susceptibility Index")
        st.warning(
            "Experimental and unvalidated. Do not use for forecasts or operational decisions."
        )
        st.image(
            products["risk"], caption="Normalized range: 0–1", clamp=True, use_container_width=True
        )
        st.json(products["risk_metadata"])

    with audit_tab:
        qc_tab, provenance_tab, downloads_tab = st.tabs(["QC", "Provenance", "Downloads"])
        with qc_tab:
            st.dataframe(pd.DataFrame(qc["checks"]), use_container_width=True, hide_index=True)
        with provenance_tab:
            st.json(products["provenance"])
        with downloads_tab:
            for path in required_outputs(output_dir):
                st.download_button(
                    f"Download {path.name}",
                    data=path.read_bytes(),
                    file_name=path.name,
                    mime="application/octet-stream",
                    use_container_width=True,
                )


if __name__ == "__main__":
    main()
