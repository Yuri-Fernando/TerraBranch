from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Annotated

import typer
import yaml
from rich.console import Console
from rich.table import Table

from terrabench.benchmark import evaluate_task, run_suite
from terrabench.ingestion import create_sample_inputs
from terrabench.pipeline import run_fire_climate
from terrabench.quality import inspect_path
from terrabench.utils.io import write_json

app = typer.Typer(help="TerraBench EarthLab: reproducible Earth-science workflows.")
analyze_app = typer.Typer(help="Run scientific analyses.")
benchmark_app = typer.Typer(help="Run scientific benchmark suites.")
task_app = typer.Typer(help="Inspect, solve, and evaluate benchmark tasks.")
sample_app = typer.Typer(help="Manage deterministic offline fixtures.")
app.add_typer(analyze_app, name="analyze")
app.add_typer(benchmark_app, name="benchmark")
app.add_typer(task_app, name="task")
app.add_typer(sample_app, name="sample")
console = Console()


def _root() -> Path:
    return Path.cwd()


def _task_path(task_id: str) -> Path:
    normalized = task_id if task_id.startswith("task_") else f"task_{task_id}"
    path = _root() / "benchmarks" / normalized
    if not path.exists():
        raise typer.BadParameter(f"unknown task: {task_id}")
    return path


@sample_app.command("create")
def sample_create(
    force: Annotated[bool, typer.Option(help="Overwrite fixture files.")] = False,
) -> None:
    files = create_sample_inputs(_root(), force=force)
    for name, path in files.items():
        console.print(f"[green]{name}[/green] {path}")


@app.command("qc")
def qc(path: Annotated[Path, typer.Argument(exists=True, dir_okay=False)]) -> None:
    report = inspect_path(path)
    report_path = path.with_name(f"{path.stem}_qc_report.json")
    write_json(report_path, report)
    console.print(f"QC {'passed' if report.passed else 'failed'}: {report_path}")
    if not report.passed:
        raise typer.Exit(1)


@analyze_app.command("fire-climate")
def fire_climate(
    state: Annotated[str, typer.Option()] = "SP",
    start: Annotated[str, typer.Option()] = "2024-08-01",
    end: Annotated[str, typer.Option()] = "2024-08-31",
    output: Annotated[Path, typer.Option()] = Path("outputs/latest"),
    seed: Annotated[int, typer.Option()] = 42,
) -> None:
    result = run_fire_climate(_root(), output, state=state, start=start, end=end, seed=seed)
    console.print(f"[bold green]Pipeline complete[/bold green]: {result.output_dir}")
    for name, path in result.files.items():
        console.print(f"  {name}: {path}")


@benchmark_app.command("run")
def benchmark_run(
    suite: Annotated[str, typer.Option(help="smoke or core")] = "smoke",
    report: Annotated[Path, typer.Option()] = Path("outputs/grader_report.json"),
) -> None:
    if suite not in {"smoke", "core"}:
        raise typer.BadParameter("suite must be smoke or core")
    result = run_suite(_root() / "benchmarks", suite, report)
    console.print(
        f"Benchmark: {result['score']:.0f}/{result['max_score']} ({result['task_count']} tasks)"
    )
    if not result["passed"]:
        raise typer.Exit(1)


@task_app.command("inspect")
def task_inspect(task_id: str) -> None:
    path = _task_path(task_id)
    definition = yaml.safe_load((path / "task.yaml").read_text(encoding="utf-8"))
    table = Table(title=definition["id"])
    table.add_column("Field")
    table.add_column("Value")
    for key in ["title", "domain", "difficulty", "runtime_limit_seconds", "memory_limit_mb"]:
        table.add_row(key, str(definition.get(key)))
    console.print(table)
    console.print((path / "prompt.md").read_text(encoding="utf-8"))


@task_app.command("solve")
def task_solve(
    task_id: str,
    output: Annotated[Path, typer.Option()] = Path("outputs/task_solution"),
) -> None:
    path = _task_path(task_id)
    output.mkdir(parents=True, exist_ok=True)
    completed = subprocess.run(
        [sys.executable, str(path / "solution" / "solve.py"), str(path / "data"), str(output)],
        check=False,
    )
    if completed.returncode:
        raise typer.Exit(completed.returncode)
    console.print(f"Reference result: {output / 'result.json'}")


@task_app.command("evaluate")
def task_evaluate(
    task_id: str,
    submission: Annotated[Path, typer.Option(exists=True)],
    report: Annotated[Path, typer.Option()] = Path("outputs/grader_report.json"),
) -> None:
    result = evaluate_task(_task_path(task_id), submission)
    write_json(report, result)
    console.print(json.dumps(result, indent=2))
    if not result["passed"]:
        raise typer.Exit(1)


@app.command("demo")
def demo(output: Annotated[Path, typer.Option()] = Path("outputs/demo")) -> None:
    run_fire_climate(_root(), output)
    report = run_suite(_root() / "benchmarks", "smoke", output / "grader_report.json")
    console.print(
        f"[bold green]Demo complete[/bold green]: pipeline + {report['task_count']} benchmarks"
    )
    if not report["passed"]:
        raise typer.Exit(1)


if __name__ == "__main__":
    app()
