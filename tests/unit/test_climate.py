import numpy as np
import pandas as pd
import pytest
import xarray as xr

from terrabench.climate import anomalies, harmonize_era5


def dataset() -> xr.Dataset:
    dims = ("time", "latitude", "longitude")
    coords = {
        "time": pd.date_range("2024-01-01", periods=3),
        "latitude": [-23.0],
        "longitude": [-46.0],
    }
    return xr.Dataset(
        {
            "t2m": (dims, np.array([273.15, 283.15, 293.15])[:, None, None], {"units": "K"}),
            "tp": (dims, np.array([0.001, 0.002, 0.003])[:, None, None], {"units": "m"}),
            "swvl1": (dims, np.array([0.2, 0.3, 0.4])[:, None, None], {"units": "m3 m-3"}),
        },
        coords=coords,
    )


def test_harmonizes_units_and_preserves_source() -> None:
    source = dataset()
    result = harmonize_era5(source)
    np.testing.assert_allclose(result.t2m[:, 0, 0], [0, 10, 20])
    np.testing.assert_allclose(result.tp[:, 0, 0], [1, 2, 3])
    assert result.t2m.attrs["units"] == "degC"
    assert source.t2m.attrs["units"] == "K"


def test_anomalies_have_units_and_zero_mean() -> None:
    result = anomalies(harmonize_era5(dataset()))
    np.testing.assert_allclose(result.t2m_anomaly.mean("time"), 0, atol=1e-12)
    assert result.t2m_anomaly.attrs["units"] == "degC"
    assert result.t2m_anomaly_z.attrs["units"] == "1"


def test_unknown_units_are_rejected() -> None:
    source = dataset()
    source.t2m.attrs["units"] = "fahrenheit"
    with pytest.raises(ValueError, match="unsupported temperature units"):
        harmonize_era5(source)
