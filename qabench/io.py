from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Iterable

from jsonschema import Draft202012Validator

from qabench.models import AgentResult, Task


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            stripped = line.strip()
            if not stripped:
                continue
            try:
                rows.append(json.loads(stripped))
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}:{line_number}: invalid JSON: {exc}") from exc
    return rows


def load_tasks(path: Path) -> list[Task]:
    return [Task.from_dict(row) for row in read_jsonl(path)]


def load_results(path: Path) -> list[AgentResult]:
    return [AgentResult.from_dict(row) for row in read_jsonl(path)]


def load_schema(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def validate_rows(rows: Iterable[dict[str, Any]], schema: dict[str, Any]) -> list[str]:
    validator = Draft202012Validator(schema)
    errors: list[str] = []
    for index, row in enumerate(rows, start=1):
        for error in sorted(validator.iter_errors(row), key=lambda err: err.path):
            location = ".".join(str(part) for part in error.absolute_path) or "<root>"
            errors.append(f"row {index} {location}: {error.message}")
    return errors
