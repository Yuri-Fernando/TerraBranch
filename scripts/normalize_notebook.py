from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any


def normalize(path: Path, kernel_name: str, display_name: str) -> None:
    notebook: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    cells = notebook.get("cells", [])
    for index, cell in enumerate(cells):
        source = cell.get("source", [])
        text = "".join(source) if isinstance(source, list) else str(source)
        digest = hashlib.sha1(f"{index}:{text}".encode(), usedforsecurity=False).hexdigest()[:12]
        cell["id"] = digest
        if cell.get("cell_type") == "code":
            cell.setdefault("execution_count", None)
            cell.setdefault("outputs", [])
    metadata = notebook.setdefault("metadata", {})
    metadata["kernelspec"] = {
        "display_name": display_name,
        "language": "python",
        "name": kernel_name,
    }
    metadata["language_info"] = {"name": "python", "version": "3.12"}
    path.write_text(json.dumps(notebook, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Normalized {path} ({len(cells)} cells, kernel={kernel_name})")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("notebook", type=Path)
    parser.add_argument("--kernel", default="terrabench-py312")
    parser.add_argument("--display-name", default="TerraBench Python 3.12")
    args = parser.parse_args()
    normalize(args.notebook, args.kernel, args.display_name)


if __name__ == "__main__":
    main()
