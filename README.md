# QA-bench

QA-bench is a SWE-bench-style scaffold for evaluating AI agents on real software Quality Assurance work.

Unlike SWE-bench, where the primary goal is to patch product code, QA-bench evaluates whether an agent can verify quality: reproduce defects, write regression tests, validate patches, triage failures, exercise UI/API behavior, and produce evidence-backed QA verdicts.

## What This Repo Contains

- `qabench/`: Python package with task/result models, validation, and scoring.
- `schemas/task.schema.json`: JSON Schema for benchmark task instances.
- `datasets/examples/tasks.jsonl`: five seed benchmark tasks covering the requested QA categories.
- `docs/benchmark-spec.md`: full benchmark proposal and implementation guidance.
- `tests/`: unit tests for loading, validation, and scoring.

## Quick Start

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pytest
qabench validate datasets/examples/tasks.jsonl
qabench validate-results examples/example-results.jsonl
qabench score datasets/examples/tasks.jsonl examples/example-results.jsonl
qabench plan datasets/examples/tasks.jsonl qa-bench-000001
```

The included scorer is intentionally conservative. It validates structured agent outputs and computes a useful first-pass score from verdict agreement, evidence presence, required assertions, forbidden outputs, test changes, and product-code edit violations. Production leaderboard runs should combine this automatic score with hidden oracle execution.

## Task Result Format

Agents should emit one JSON object per task:

```json
{
  "task_id": "qa-bench-000001",
  "summary": "Reproduced the duplicate-create API bug.",
  "reproduction_steps": ["Run pytest tests/test_create_project.py"],
  "test_files_changed": ["tests/test_create_project.py"],
  "product_files_changed": [],
  "commands_run": ["pytest tests/test_create_project.py -q"],
  "observed_behavior": "Second create returned 201.",
  "expected_behavior": "Second create should return 409.",
  "verdict": "reproduced",
  "evidence": ["pytest output shows assertion: expected 409, got 201"],
  "risk_notes": ["Duplicate records can be created under retry."]
}
```

## Core Commands

Validate a dataset:

```bash
qabench validate datasets/examples/tasks.jsonl
```

Score agent results:

```bash
qabench score datasets/examples/tasks.jsonl examples/example-results.jsonl
```

Show a task prompt suitable for an agent:

```bash
qabench prompt datasets/examples/tasks.jsonl qa-bench-000001
```

Prepare a pinned repository checkout for a real task:

```bash
qabench materialize datasets/examples/tasks.jsonl qa-bench-000001
```

The example dataset uses placeholder repositories, so `materialize` is mainly for real tasks you add.

## Next Implementation Steps

1. Add repository checkout and Docker execution under `qabench/harness.py`.
2. Store hidden oracle tests outside public datasets.
3. Add per-language setup adapters for Python, Node, Go, Java, and Rust.
4. Add artifact capture for logs, screenshots, traces, and changed files.
5. Create a leaderboard runner that combines automatic scoring and human review.
