from __future__ import annotations

import json
from pathlib import Path

import typer

from qabench.io import load_results, load_schema, load_tasks, read_jsonl, validate_rows
from qabench.harness import build_harness_plan, materialize_task
from qabench.prompting import render_agent_prompt
from qabench.scoring import score_result

app = typer.Typer(help="QA-bench dataset and result utilities.")


@app.command()
def validate(
    dataset: Path = typer.Argument(..., help="Path to a QA-bench JSONL dataset."),
    schema: Path = typer.Option(Path("schemas/task.schema.json"), help="Path to the task JSON Schema."),
) -> None:
    """Validate a task dataset against the public schema."""
    rows = read_jsonl(dataset)
    errors = validate_rows(rows, load_schema(schema))
    if errors:
        for error in errors:
            typer.echo(error)
        raise typer.Exit(code=1)
    typer.echo(f"validated {len(rows)} task(s)")


@app.command()
def validate_results(
    results: Path = typer.Argument(..., help="Path to JSONL agent results."),
    schema: Path = typer.Option(Path("schemas/result.schema.json"), help="Path to the result JSON Schema."),
) -> None:
    """Validate structured agent results against the public schema."""
    rows = read_jsonl(results)
    errors = validate_rows(rows, load_schema(schema))
    if errors:
        for error in errors:
            typer.echo(error)
        raise typer.Exit(code=1)
    typer.echo(f"validated {len(rows)} result(s)")


@app.command()
def score(
    dataset: Path = typer.Argument(..., help="Path to a QA-bench JSONL dataset."),
    results: Path = typer.Argument(..., help="Path to JSONL agent results."),
) -> None:
    """Score agent results with the public first-pass scorer."""
    tasks = {task.task_id: task for task in load_tasks(dataset)}
    result_rows = load_results(results)
    seen_task_ids = set()
    breakdowns = []
    for result in result_rows:
        seen_task_ids.add(result.task_id)
        task = tasks.get(result.task_id)
        if task is None:
            breakdowns.append(
                {
                    "task_id": result.task_id,
                    "score": 0.0,
                    "max_score": 5.0,
                    "passed": False,
                    "reasons": [],
                    "violations": ["result references unknown task_id"],
                }
            )
            continue
        breakdowns.append(score_result(task, result).as_dict())

    for task_id in sorted(set(tasks) - seen_task_ids):
        breakdowns.append(
            {
                "task_id": task_id,
                "score": 0.0,
                "max_score": 5.0,
                "passed": False,
                "reasons": [],
                "violations": ["missing result for task"],
            }
        )

    total = sum(item["score"] for item in breakdowns)
    max_total = sum(item["max_score"] for item in breakdowns)
    summary = {
        "tasks_scored": len(breakdowns),
        "total_score": round(total, 2),
        "max_score": round(max_total, 2),
        "average_score": round(total / len(breakdowns), 2) if breakdowns else 0.0,
        "pass_rate": round(sum(1 for item in breakdowns if item["passed"]) / len(breakdowns), 4) if breakdowns else 0.0,
        "results": breakdowns,
    }
    typer.echo(json.dumps(summary, indent=2, sort_keys=True))


@app.command()
def prompt(
    dataset: Path = typer.Argument(..., help="Path to a QA-bench JSONL dataset."),
    task_id: str = typer.Argument(..., help="Task id to render."),
) -> None:
    """Render an agent-facing prompt for one task."""
    for task in load_tasks(dataset):
        if task.task_id == task_id:
            typer.echo(render_agent_prompt(task))
            return
    raise typer.BadParameter(f"task_id not found: {task_id}")


@app.command()
def plan(
    dataset: Path = typer.Argument(..., help="Path to a QA-bench JSONL dataset."),
    task_id: str = typer.Argument(..., help="Task id to plan."),
    workspace: Path = typer.Option(Path(".qabench-runs"), help="Workspace for task checkouts."),
) -> None:
    """Show the harness execution plan for one task."""
    task = _find_task(dataset, task_id)
    harness_plan = build_harness_plan(task, workspace)
    typer.echo(json.dumps({"task_id": harness_plan.task_id, "checkout_dir": str(harness_plan.checkout_dir), "steps": harness_plan.steps}, indent=2))


@app.command()
def materialize(
    dataset: Path = typer.Argument(..., help="Path to a QA-bench JSONL dataset."),
    task_id: str = typer.Argument(..., help="Task id to materialize."),
    workspace: Path = typer.Option(Path(".qabench-runs"), help="Workspace for task checkouts."),
) -> None:
    """Clone and prepare one task workspace."""
    task = _find_task(dataset, task_id)
    harness_plan = materialize_task(task, workspace)
    typer.echo(f"prepared {task.task_id} at {harness_plan.checkout_dir.parent}")


def _find_task(dataset: Path, task_id: str):
    for task in load_tasks(dataset):
        if task.task_id == task_id:
            return task
    raise typer.BadParameter(f"task_id not found: {task_id}")
