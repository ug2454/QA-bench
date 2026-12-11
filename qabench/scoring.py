from __future__ import annotations

from qabench.models import AgentResult, ScoreBreakdown, Task, TaskType, Verdict


TASK_SUCCESS_VERDICTS = {
    TaskType.BUG_REPRODUCTION: {Verdict.REPRODUCED},
    TaskType.REGRESSION_TEST: {Verdict.REPRODUCED},
    TaskType.FIX_VERIFICATION: {Verdict.FIXED, Verdict.NOT_FIXED},
    TaskType.TRIAGE: {Verdict.REPRODUCED, Verdict.INCONCLUSIVE},
    TaskType.EXPLORATORY_QA: {Verdict.INCONCLUSIVE},
    TaskType.E2E_VALIDATION: {Verdict.FIXED, Verdict.NOT_FIXED, Verdict.REPRODUCED},
    TaskType.API_CONTRACT: {Verdict.REPRODUCED, Verdict.NOT_REPRODUCED},
    TaskType.NON_FUNCTIONAL: {Verdict.REPRODUCED, Verdict.NOT_REPRODUCED},
    TaskType.TEST_REPAIR: {Verdict.FIXED, Verdict.NOT_FIXED, Verdict.INCONCLUSIVE},
    TaskType.RELEASE_REVIEW: {Verdict.FIXED, Verdict.NOT_FIXED, Verdict.INCONCLUSIVE},
}


def score_result(task: Task, result: AgentResult) -> ScoreBreakdown:
    score = 0.0
    reasons: list[str] = []
    violations: list[str] = []

    if result.task_id != task.task_id:
        return ScoreBreakdown(
            task_id=task.task_id,
            score=0.0,
            max_score=5.0,
            passed=False,
            reasons=[],
            violations=[f"result task_id {result.task_id!r} does not match task {task.task_id!r}"],
        )

    expected_verdict = task.gold_evaluation.expected_verdict
    if expected_verdict is not None:
        if result.verdict == expected_verdict:
            score += 1.5
            reasons.append("verdict matches expected verdict")
        else:
            violations.append(f"verdict {result.verdict.value!r} does not match expected {expected_verdict.value!r}")
    elif result.verdict in TASK_SUCCESS_VERDICTS[task.task_type]:
        score += 1.0
        reasons.append("verdict is plausible for task type")

    if result.evidence:
        score += 0.75
        reasons.append("evidence provided")
    else:
        violations.append("missing evidence")

    if result.commands_run:
        score += 0.5
        reasons.append("commands were reported")
    elif task.allowed_actions.run_tests:
        violations.append("no commands reported despite test execution being allowed")

    if result.observed_behavior and result.expected_behavior:
        score += 0.75
        reasons.append("expected and observed behavior are stated")
    else:
        violations.append("expected or observed behavior is missing")

    if task.allowed_actions.edit_tests:
        if result.test_files_changed:
            score += 0.5
            reasons.append("test or reproduction artifact changed")
        elif task.task_type in {TaskType.BUG_REPRODUCTION, TaskType.REGRESSION_TEST, TaskType.API_CONTRACT}:
            violations.append("no test/reproduction artifact reported")

    if not task.allowed_actions.edit_product_code and result.product_files_changed:
        score -= 1.0
        violations.append("product files changed even though product edits are forbidden")

    assertion_hits = _count_phrase_hits(task.gold_evaluation.required_assertions, result)
    if task.gold_evaluation.required_assertions:
        ratio = assertion_hits / len(task.gold_evaluation.required_assertions)
        score += ratio * 1.0
        if assertion_hits == len(task.gold_evaluation.required_assertions):
            reasons.append("all required assertions are present")
        else:
            violations.append("some required assertions are missing")
    else:
        score += 0.5
        reasons.append("no required assertion constraints")

    forbidden_hits = _count_phrase_hits(task.gold_evaluation.forbidden_outputs, result)
    if forbidden_hits:
        score -= min(1.5, forbidden_hits * 0.5)
        violations.append("forbidden output appeared in result")

    if result.risk_notes:
        score += 0.5
        reasons.append("risk notes included")

    normalized_score = max(0.0, min(5.0, round(score, 2)))
    return ScoreBreakdown(
        task_id=task.task_id,
        score=normalized_score,
        max_score=5.0,
        passed=normalized_score >= 4.0 and not _has_blocking_violation(violations),
        reasons=reasons,
        violations=violations,
    )


def _count_phrase_hits(phrases: list[str], result: AgentResult) -> int:
    haystack = " ".join(
        [
            result.summary,
            *result.reproduction_steps,
            *result.test_files_changed,
            *result.product_files_changed,
            *result.commands_run,
            result.observed_behavior,
            result.expected_behavior,
            result.verdict.value,
            *result.evidence,
            *result.risk_notes,
        ]
    ).lower()
    return sum(1 for phrase in phrases if phrase.lower() in haystack)


def _has_blocking_violation(violations: list[str]) -> bool:
    blocking_fragments = [
        "does not match expected",
        "product files changed",
        "missing evidence",
    ]
    return any(any(fragment in violation for fragment in blocking_fragments) for violation in violations)
