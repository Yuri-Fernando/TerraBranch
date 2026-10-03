import numpy as np
import pandas as pd
import xarray as xr

from terrabench.quality import inspect_dataset


def test_qc_detects_duplicate_time_and_missing_units() -> None:
    data = xr.Dataset(
        {"value": (("time", "latitude", "longitude"), np.ones((2, 1, 1)))},
        coords={"time": [pd.Timestamp("2024-01-01")] * 2, "latitude": [-23], "longitude": [-46]},
    )
    report = inspect_dataset(data)
    failures = {check.name for check in report.checks if not check.passed}
    assert {"unique_timestamps", "units", "cf_metadata"} <= failures
    assert not report.passed
