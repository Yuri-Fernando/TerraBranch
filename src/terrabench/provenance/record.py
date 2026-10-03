from __future__ import annotations

import importlib.metadata
import subprocess
import uuid
from pathlib import Path
from typing import Any

from terrabench.models import ProvenanceRecord
from terrabench.utils.io import sha256


def _version(package: str) -> str:
    try:
        return importlib.metadata.version(package)
    except importlib.metadata.PackageNotFoundError:
        return "not-installed"


def _git_commit() -> str | None:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"], stderr=subprocess.DEVNULL, text=True, timeout=2
        ).strip()
    except (OSError, subprocess.SubprocessError):
        return None


def build_provenance(
    *,
    command: str,
    inputs: list[Path],
    source: list[dict[str, Any]],
    bbox: tuple[float, float, float, float],
    start: str,
    end: str,
    parameters: dict[str, Any],
    transformations: list[str],
    seed: int,
) -> ProvenanceRecord:
    return ProvenanceRecord(
        run_id=str(uuid.uuid4()),
        command=command,
        source=source,
        spatial_query={"bbox": bbox, "crs": "EPSG:4326"},
        temporal_query={"start": start, "end": end},
        parameters=parameters,
        transformations=transformations,
        checksums={path.name: sha256(path) for path in inputs if path.exists()},
        software_versions={
            name: _version(name)
            for name in [
                "terrabench-earthlab",
                "numpy",
                "pandas",
                "xarray",
                "geopandas",
                "rasterio",
            ]
        },
        git_commit=_git_commit(),
        random_seed=seed,
    )
