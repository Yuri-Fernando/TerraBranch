from pathlib import Path

from terrabench.benchmark import run_suite


def test_smoke_suite(tmp_path: Path) -> None:
    report = run_suite(Path("benchmarks"), "smoke", tmp_path / "grader_report.json")
    assert report["passed"]
    assert report["task_count"] == 5
    assert report["score"] == 500
