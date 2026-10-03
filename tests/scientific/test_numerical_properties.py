import numpy as np
import xarray as xr

from terrabench.fire import susceptibility


def test_susceptibility_is_bounded_and_deterministic() -> None:
    coords = {"time": [0, 1, 2], "latitude": [-23.0], "longitude": [-46.0, -45.0]}
    values = np.array([[[-1.0, 0.0]], [[0.0, 1.0]], [[2.0, -1.0]]])
    analysis = xr.Dataset(
        {
            "t2m_anomaly_z": (("time", "latitude", "longitude"), values),
            "tp_anomaly_z": (("time", "latitude", "longitude"), -values),
            "swvl1_anomaly_z": (("time", "latitude", "longitude"), -values / 2),
        },
        coords=coords,
    )
    first = susceptibility(analysis)
    second = susceptibility(analysis)
    np.testing.assert_array_equal(first, second)
    assert float(first.min()) >= 0
    assert float(first.max()) <= 1
