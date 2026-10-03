from __future__ import annotations

from pathlib import Path

import yaml

from terrabench.models import DataContract


class ContractRegistry:
    def __init__(self, directory: Path) -> None:
        self.directory = directory

    def load(self, name: str) -> DataContract:
        path = self.directory / f"{name}.yaml"
        if not path.exists():
            raise KeyError(f"unknown contract: {name}")
        return DataContract.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))

    def names(self) -> list[str]:
        return sorted(path.stem for path in self.directory.glob("*.yaml"))
