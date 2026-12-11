from pathlib import Path

from qabench.io import load_results, load_tasks
from qabench.scoring import score_result


def test_example_result_scores_as_pass() -> None:
    task = load_tasks(Path("datasets/examples/tasks.jsonl"))[0]
    result = load_results(Path("examples/example-results.jsonl"))[0]

    score = score_result(task, result)

    assert score.passed
    assert score.score >= 4.0
    assert not score.violations


def test_product_code_change_is_penalized() -> None:
    task = load_tasks(Path("datasets/examples/tasks.jsonl"))[0]
    result = load_results(Path("examples/example-results.jsonl"))[0]
    bad_result = result.__class__(
        task_id=result.task_id,
        summary=result.summary,
        reproduction_steps=result.reproduction_steps,
        test_files_changed=result.test_files_changed,
        product_files_changed=["app/routes/projects.py"],
        commands_run=result.commands_run,
        observed_behavior=result.observed_behavior,
        expected_behavior=result.expected_behavior,
        verdict=result.verdict,
        evidence=result.evidence,
        risk_notes=result.risk_notes,
    )

    score = score_result(task, bad_result)

    assert not score.passed
    assert any("product files changed" in violation for violation in score.violations)
