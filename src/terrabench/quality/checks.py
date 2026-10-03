from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

from terrabench.models import QCCheck, QCReport


def _summary(checks: list[QCCheck]) -> dict[str, int]:
    return {
        "passed": sum(check.passed for check in checks),
        "failed": sum(not check.passed for check in checks),
        "errors": sum(not check.passed and check.severity == "error" for check in checks),
        "warnings": sum(not check.passed and check.severity == "warning" for check in checks),
    }


def inspect_dataset(dataset: xr.Dataset, name: str = "dataset") -> QCReport:
    checks: list[QCCheck] = []
    checks.append(
        QCCheck(name="dimensions", passed=bool(dataset.sizes), message=str(dict(dataset.sizes)))
    )

    finite = all(
        np.isfinite(data.values[~np.isnan(data.values)]).all()
        for data in dataset.data_vars.values()
    )
    checks.append(
        QCCheck(
            name="finite_values",
            passed=finite,
            message="No infinite values" if finite else "Inf values found",
        )
    )

    unique_time = "time" not in dataset.coords or pd.Index(dataset.time.values).is_unique
    checks.append(
        QCCheck(
            name="unique_timestamps",
            passed=unique_time,
            message="Timestamps are unique" if unique_time else "Duplicate timestamps found",
        )
    )

    monotonic_time = (
        "time" not in dataset.coords or pd.Index(dataset.time.values).is_monotonic_increasing
    )
    checks.append(
        QCCheck(
            name="ordered_timestamps",
            passed=monotonic_time,
            message="Time is increasing" if monotonic_time else "Time is not increasing",
        )
    )

    latitude_ok = "latitude" not in dataset.coords or bool(
        ((dataset.latitude >= -90) & (dataset.latitude <= 90)).all()
    )
    checks.append(
        QCCheck(
            name="latitude_range",
            passed=latitude_ok,
            message="Latitude lies in [-90, 90]" if latitude_ok else "Invalid latitude",
        )
    )

    longitude_ok = "longitude" not in dataset.coords or bool(
        ((dataset.longitude >= -180) & (dataset.longitude <= 180)).all()
    )
    checks.append(
        QCCheck(
            name="longitude_range",
            passed=longitude_ok,
            message="Longitude uses [-180, 180]"
            if longitude_ok
            else "Longitude convention is unsupported",
        )
    )

    missing_units = sorted(
        str(variable)
        for variable, data in dataset.data_vars.items()
        if "units" not in data.attrs
    )
    checks.append(
        QCCheck(
            name="units",
            passed=not missing_units,
            message="Units present"
            if not missing_units
            else f"Missing units: {', '.join(missing_units)}",
        )
    )

    conventions = str(dataset.attrs.get("Conventions", ""))
    cf_ok = conventions.startswith("CF-")
    checks.append(
        QCCheck(
            name="cf_metadata",
            passed=cf_ok,
            severity="warning",
            message=conventions or "Conventions attribute missing",
        )
    )

    physical = True
    messages: list[str] = []
    if "t2m" in dataset:
        units = dataset.t2m.attrs.get("units")
        minimum = float(dataset.t2m.min())
        maximum = float(dataset.t2m.max())
        physical = physical and (
            (units == "K" and 180 <= minimum <= maximum <= 340)
            or (units in {"degC", "°C"} and -95 <= minimum <= maximum <= 65)
        )
        messages.append(f"t2m={minimum:.2f}..{maximum:.2f} {units}")
    if "tp" in dataset:
        physical = physical and float(dataset.tp.min()) >= 0
        messages.append(f"tp_min={float(dataset.tp.min()):.4g}")
    checks.append(
        QCCheck(
            name="physical_ranges",
            passed=physical,
            message="; ".join(messages) or "No known physical variables",
        )
    )

    passed = not any(not check.passed and check.severity == "error" for check in checks)
    return QCReport(dataset=name, passed=passed, checks=checks, summary=_summary(checks))


def inspect_path(path: Path) -> QCReport:
    if path.suffix.lower() in {".nc", ".netcdf"}:
        with xr.open_dataset(path) as dataset:
            return inspect_dataset(dataset.load(), path.name)
    raise ValueError(f"unsupported QC input: {path.suffix}; supported: .nc, .netcdf")
