from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

import numpy as np
import yaml

from terrabench.utils.io import write_json


def _compare(
    expected: Any, actual: Any, path: str, rtol: float, atol: float, failures: list[str]
) -> None:
    if isinstance(expected, dict):
        if not isinstance(actual, dict):
            failures.append(f"{path}: expected object")
            return
        for key, value in expected.items():
            if key not in actual:
                failures.append(f"{path}.{key}: missing")
            else:
                _compare(value, actual[key], f"{path}.{key}", rtol, atol, failures)
    elif isinstance(expected, list):
        try:
            np.testing.assert_allclose(actual, expected, rtol=rtol, atol=atol)
        except (AssertionError, TypeError, ValueError):
            if actual != expected:
                failures.append(f"{path}: values differ")
    elif isinstance(expected, (int, float)) and not isinstance(expected, bool):
        try:
            np.testing.assert_allclose(actual, expected, rtol=rtol, atol=atol)
        except (AssertionError, TypeError, ValueError):
            failures.append(f"{path}: expected {expected!r}, got {actual!r}")
    elif actual != expected:
        failures.append(f"{path}: expected {expected!r}, got {actual!r}")


def evaluate_task(task_dir: Path, submission: Path) -> dict[str, Any]:
    definition = yaml.safe_load((task_dir / "task.yaml").read_text(encoding="utf-8"))
    expected = json.loads((task_dir / "data" / "expected.json").read_text(encoding="utf-8"))
    result_path = submission / "result.json" if submission.is_dir() else submission
    failures: list[str] = []
    if not result_path.exists():
        failures.append("result.json: missing")
        actual: Any = {}
    else:
        try:
            actual = json.loads(result_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as error:
            actual = {}
            failures.append(f"result.json: invalid JSON ({error})")
    tolerance = definition.get("scientific_tolerances", {})
    _compare(
        expected,
        actual,
        "result",
        float(tolerance.get("rtol", 1e-6)),
        float(tolerance.get("atol", 1e-8)),
        failures,
    )
    score = 100.0 if not failures else max(0.0, 100.0 - 20.0 * len(failures))
    return {
        "task_id": definition["id"],
        "passed": not failures,
        "score": score,
        "max_score": 100,
        "failures": failures,
        "dimensions": definition.get("scoring_dimensions", {}),
        "tolerances": tolerance,
    }


def run_suite(benchmark_root: Path, suite: str, report_path: Path) -> dict[str, Any]:
    task_dirs = sorted(path for path in benchmark_root.glob("task_*"))
    if suite == "smoke":
        task_dirs = task_dirs[:5]
    results: list[dict[str, Any]] = []
    for task_dir in task_dirs:
        started = time.perf_counter()
        with tempfile.TemporaryDirectory(prefix=f"terrabench-{task_dir.name}-") as temporary:
            output = Path(temporary)
            definition = yaml.safe_load((task_dir / "task.yaml").read_text(encoding="utf-8"))
            completed = subprocess.run(
                [
                    sys.executable,
                    str(task_dir / "solution" / "solve.py"),
                    str(task_dir / "data"),
                    str(output),
                ],
                capture_output=True,
                text=True,
                timeout=int(definition.get("runtime_limit_seconds", 30)),
                check=False,
            )
            if completed.returncode == 0:
                result = evaluate_task(task_dir, output)
            else:
                result = {
                    "task_id": definition["id"],
                    "passed": False,
                    "score": 0.0,
                    "max_score": 100,
                    "failures": [completed.stderr.strip() or "reference solution failed"],
                }
            result["runtime_seconds"] = round(time.perf_counter() - started, 6)
            results.append(result)
    report = {
        "suite": suite,
        "passed": bool(results) and all(result["passed"] for result in results),
        "task_count": len(results),
        "score": sum(result["score"] for result in results),
        "max_score": sum(result["max_score"] for result in results),
        "results": results,
    }
    write_json(report_path, report)
    return report
