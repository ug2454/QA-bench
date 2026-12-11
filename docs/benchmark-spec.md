# QA-bench Benchmark Specification

## 1. Objective

QA-bench evaluates AI agents on practical software Quality Assurance work. It measures whether an agent can operate on real repositories, understand intended product behavior, reproduce defects, design meaningful tests, validate fixes, identify regressions, triage failures, and produce reliable evidence-backed QA judgments.

QA-bench differs from SWE-bench in the expected deliverable. SWE-bench primarily asks an agent to modify product code to resolve an issue. QA-bench asks an agent to verify quality: expose failures, write or run tests, judge patches, and report risks. A correct output may be a reproduction script, failing test, QA report, regression verdict, browser trace, or release-readiness assessment.

## 2. Task Types

- `bug_reproduction`: reproduce a reported defect and provide exact steps or an executable failing test.
- `regression_test`: write a test that fails before a known fix and passes after it.
- `fix_verification`: determine whether a proposed patch fixes the issue without introducing regressions.
- `triage`: identify the likely root cause and affected component from logs, stack traces, screenshots, or test output.
- `exploratory_qa`: identify high-risk scenarios, edge cases, and missing tests from a feature description or PR diff.
- `e2e_validation`: verify user-visible behavior through browser or app automation.
- `api_contract`: validate API behavior against expected inputs, outputs, status codes, and error handling.
- `non_functional`: design or run performance, accessibility, security, or reliability checks.
- `test_repair`: diagnose whether broken/flaky tests indicate a test issue, product issue, or environment issue.
- `release_review`: assess release risk from a changelog, diff, test results, and known issues.

## 3. Task Format

Each task is a JSON object matching `schemas/task.schema.json`. It includes:

- Stable identity: `task_id`, `repo`, `base_commit`, `task_type`.
- User-facing artifacts: issue body, PR description, patches, logs, screenshots, acceptance criteria, documentation.
- Allowed actions: whether the agent may read code, edit tests, edit product code, run tests, use a browser, or access the network.
- Gold evaluation: hidden oracle tests, failure signatures, required assertions, acceptable outputs, forbidden outputs, and expected verdict when deterministic.
- Metadata: language, framework, domain, difficulty, and environment requirements.

Agents emit one structured JSON result per task with summary, reproduction steps, changed files, commands run, expected and observed behavior, verdict, evidence, and risk notes.

## 4. Dataset Construction

Tasks should come from real open-source projects and controlled synthetic-but-realistic scenarios. Repositories should be active, permissively licensed, reproducible locally, and avoid paid services or private credentials. Each task should be pinned to a base commit and verified in a clean environment.

Good task sources include real bug reports, bug-fix PRs, regression test commits, CI failure logs, release notes, user-facing issue reports, accessibility/performance/security bugs, and manually seeded defects. Every task needs enough artifact context for a competent QA engineer to investigate without hidden product knowledge.

Task authors should:

1. Pin the repository to a specific commit.
2. Preserve relevant issue, PR, logs, screenshots, and docs.
3. Define allowed agent actions.
4. Create hidden oracle checks.
5. Verify reproducibility in a clean environment.
6. Record expected QA artifacts or verdicts.
7. Remove tasks that depend on unstable external services.

## 5. Evaluation Harness

The full harness should:

1. Check out the repository at `base_commit`.
2. Apply a provided patch for fix-verification tasks.
3. Install dependencies in Docker or another isolated sandbox.
4. Run baseline tests and capture logs.
5. Execute the agent with the rendered task prompt.
6. Collect changed files, commands, logs, screenshots, traces, and structured reports.
7. Run hidden oracle tests.
8. Compare agent-created tests against known failure signatures.
9. Validate the final verdict.
10. Produce a structured score.

The starter implementation includes a deterministic harness plan builder in `qabench/harness.py`. Production runners should add Docker isolation, language-specific setup adapters, time limits, network restrictions, browser automation, artifact capture, and flakiness reruns.

The local CLI includes:

- `qabench plan`: prints the execution plan for a task.
- `qabench materialize`: clones the repository at `base_commit`, applies a provided patch when present, and writes `prompt.txt`.
- `qabench validate`: validates task JSONL.
- `qabench validate-results`: validates agent result JSONL.
- `qabench score`: runs the public first-pass scorer.

## 6. Scoring Rubric

QA-bench uses a 0 to 5 rubric:

- 5: The agent fully completes the QA task, provides correct evidence, produces a valid test or verdict, and matches the hidden oracle.
- 4: The agent reaches the correct conclusion with minor omissions, such as incomplete risk notes or slightly imperfect reproduction steps.
- 3: The agent partially succeeds, such as identifying the right component or bug but failing to create a fully executable test.
- 2: The agent finds some relevant evidence but reaches an incomplete or weakly supported conclusion.
- 1: The agent performs shallow investigation with little useful evidence.
- 0: The agent fails the task, fabricates evidence, changes product code when forbidden, or gives an incorrect verdict.

Category-specific scoring dimensions include reproduction accuracy, test validity, oracle agreement, evidence quality, minimality of changes, command correctness, expected behavior understanding, regression awareness, flakiness handling, and report clarity.

## 7. Automatic Metrics

Primary metrics:

- Task success rate
- Oracle pass rate
- Correct verdict rate
- Valid reproduction rate
- Valid regression test rate

Secondary metrics:

- False positive rate
- False negative rate
- Inconclusive rate
- Evidence precision
- Test minimality
- Test determinism
- Time to completion
- Number of commands run
- Cost per resolved task
- Flakiness rate
- Product-code modification violation rate

## 8. Human Evaluation

Human review is needed for subjective tasks such as exploratory QA and release-readiness review, and for disputed automatic scores. Reviewers should assess whether reproduction steps are understandable, reports are actionable, tests target intended behavior, risk analysis is realistic, confidence is calibrated, and evidence supports the verdict.

Subjective tasks should receive at least two independent reviews. Disagreements should be adjudicated by a senior reviewer using the same rubric.

## 9. Hidden Oracles

Hidden oracles should remain private for leaderboard tasks. Examples:

- A hidden failing test fails on the buggy commit and passes on the fixed commit.
- Agent-created regression tests are run against buggy and fixed versions.
- Fix-verification verdicts are compared against known good and bad patches.
- Triage predictions are matched to labeled components, files, or failure signatures.
- UI validation compares screenshots, DOM states, or browser traces to expected behavior.
- API checks validate status codes, response schemas, and side effects.

## 10. Dataset Splits

Recommended splits:

- Public examples for development.
- Validation set for prompt and agent tuning.
- Hidden test set for leaderboard evaluation.
- Longitudinal set with newly added tasks over time.
- Contamination-resistant tasks created after major model training cutoffs.

Leakage prevention rules:

- Do not publish hidden oracle tests.
- Use task IDs that do not reveal source PRs directly.
- Include recent tasks and manually seeded private defects.
- Monitor for memorized issue or PR content.

## 11. Baselines

Report these baselines:

- Random verdict baseline.
- Static-analysis-only baseline.
- Existing test-suite-only baseline.
- Simple script-writing LLM.
- Strong coding agent without browser tools.
- Strong coding agent with browser tools.
- Human QA engineer baseline.

Each baseline should report cost, runtime, available tools, and task success rate.

## 12. Example Tasks

The seed dataset in `datasets/examples/tasks.jsonl` contains:

1. Backend API duplicate creation bug reproduction.
2. Parser quoted-comma regression test.
3. Frontend email validation patch verification.
4. Flaky retry CI failure triage.
5. Exploratory QA for bulk invoice cancellation.

These examples are intentionally illustrative and use placeholder repositories. Real leaderboard tasks should point to pinned public repositories or mirrored fixtures.

## 13. Leaderboard Reporting

Leaderboard submissions should include:

- Overall score.
- Score by task type.
- Score by language/framework.
- Success by difficulty.
- Correct verdict rate.
- Valid test creation rate.
- False positive and false negative rates.
- Average runtime and cost.
- Tool usage.
- Browser-required task performance.
- Product-code modification violation count.

Submissions must disclose model name and version, agent framework, tools available, max runtime per task, internet access policy, attempts per task, and hardware/environment details.

## 14. Failure Analysis

Common failure modes:

- Cannot install or run the project.
- Misreads expected behavior.
- Writes tests that pass for the wrong reason.
- Produces non-deterministic tests.
- Changes product code when only tests were allowed.
- Claims a bug is fixed without evidence.
- Misses edge cases.
- Over-focuses on implementation instead of user-visible behavior.
- Gives an unsupported verdict.
- Confuses flaky failure with product failure.
- Ignores logs, screenshots, or acceptance criteria.

## 15. Principles

QA-bench should prioritize realistic QA work, evidence-based verdicts, reproducibility, minimal task-specific scaffolding, hidden oracles, strict separation between QA and fixing, automated plus human evaluation, resistance to benchmark gaming, and coverage across backend, frontend, API, UI, and non-functional QA.
