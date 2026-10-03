from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, Literal

from pydantic import BaseModel, Field, model_validator


class DataContract(BaseModel):
    name: str
    units: str | None = None
    crs: str | None = None
    dims: list[str] = Field(default_factory=list)
    temporal_frequency: str | None = None
    valid_range: tuple[float, float] | None = None
    nodata_policy: str = "NaN"
    aggregation_semantics: str | None = None
    source: str
    version: str
    kind: Literal["continuous", "categorical", "vector", "table"] = "continuous"
    allowed_resampling: list[str] = Field(default_factory=lambda: ["nearest"])

    @model_validator(mode="after")
    def categorical_resampling_is_safe(self) -> DataContract:
        if self.kind == "categorical" and any(
            method != "nearest" for method in self.allowed_resampling
        ):
            raise ValueError("categorical data may only use nearest-neighbour resampling")
        return self


class QCCheck(BaseModel):
    name: str
    passed: bool
    severity: Literal["info", "warning", "error"] = "error"
    message: str


class QCReport(BaseModel):
    dataset: str
    generated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    passed: bool
    checks: list[QCCheck]
    summary: dict[str, int]


class ProvenanceRecord(BaseModel):
    run_id: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    command: str
    source: list[dict[str, Any]]
    spatial_query: dict[str, Any]
    temporal_query: dict[str, Any]
    parameters: dict[str, Any]
    transformations: list[str]
    checksums: dict[str, str]
    software_versions: dict[str, str]
    git_commit: str | None = None
    random_seed: int


class EnvironmentalEvent(BaseModel):
    event_id: str
    type: Literal["heat_drought_fire"] = "heat_drought_fire"
    start: str
    end: str
    bbox: tuple[float, float, float, float]
    temperature_anomaly_c: float
    precipitation_anomaly_z: float
    soil_moisture_anomaly_z: float
    fire_count: int
    mean_frp: float
    dominant_land_cover: str
