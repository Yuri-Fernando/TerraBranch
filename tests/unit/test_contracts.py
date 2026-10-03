import pytest
from pydantic import ValidationError

from terrabench.models import DataContract


def test_categorical_contract_rejects_bilinear_resampling() -> None:
    with pytest.raises(ValidationError, match="nearest-neighbour"):
        DataContract(
            name="land_cover",
            units="class_id",
            source="test",
            version="1",
            kind="categorical",
            allowed_resampling=["nearest", "bilinear"],
        )
