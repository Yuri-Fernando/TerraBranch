from __future__ import annotations

import ast
import json
from pathlib import Path


def test_dashboard_is_valid_python() -> None:
    source = Path("apps/dashboard.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    functions = {node.name for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)}
    assert {"main", "load_products", "generate_demo", "required_outputs"} <= functions


def test_end_to_end_notebook_has_tutorial_structure() -> None:
    path = Path("notebooks/scientific_validation/terrabench_climate_fire_tutorial.ipynb")
    notebook = json.loads(path.read_text(encoding="utf-8"))
    assert notebook["nbformat"] == 4
    assert len(notebook["cells"]) >= 12
    text = "\n".join("".join(cell["source"]) for cell in notebook["cells"])
    assert "run_fire_climate" in text
    assert "run_suite" in text
    assert "Exercise" in text
    assert "Pitfalls and extensions" in text
    code_cells = [cell for cell in notebook["cells"] if cell["cell_type"] == "code"]
    assert code_cells
    assert all(cell["execution_count"] is None for cell in code_cells)
    assert all(cell["outputs"] == [] for cell in code_cells)
    assert all(cell.get("id") for cell in notebook["cells"])
    assert notebook["metadata"]["kernelspec"]["name"] == "terrabench-py312"
