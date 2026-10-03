import numpy as np
import xarray as xr

from terrabench.remote_sensing import ndvi


def test_ndvi_masks_zero_denominator() -> None:
    nir = xr.DataArray([0.8, 0.0])
    red = xr.DataArray([0.2, 0.0])
    result = ndvi(nir, red)
    np.testing.assert_allclose(result[0], 0.6)
    assert np.isnan(result[1])
