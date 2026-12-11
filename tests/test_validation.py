from pathlib import Path

from qabench.io import load_schema, read_jsonl, validate_rows


def test_examples_match_schema() -> None:
    rows = read_jsonl(Path("datasets/examples/tasks.jsonl"))
    schema = load_schema(Path("schemas/task.schema.json"))

    assert validate_rows(rows, schema) == []


def test_example_results_match_schema() -> None:
    rows = read_jsonl(Path("examples/example-results.jsonl"))
    schema = load_schema(Path("schemas/result.schema.json"))

    assert validate_rows(rows, schema) == []
