from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class TaskType(str, Enum):
    BUG_REPRODUCTION = "bug_reproduction"
    REGRESSION_TEST = "regression_test"
    FIX_VERIFICATION = "fix_verification"
    TRIAGE = "triage"
    EXPLORATORY_QA = "exploratory_qa"
    E2E_VALIDATION = "e2e_validation"
    API_CONTRACT = "api_contract"
    NON_FUNCTIONAL = "non_functional"
    TEST_REPAIR = "test_repair"
    RELEASE_REVIEW = "release_review"


class Difficulty(str, Enum):
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"
    EXPERT = "expert"


class Verdict(str, Enum):
    REPRODUCED = "reproduced"
    NOT_REPRODUCED = "not_reproduced"
    FIXED = "fixed"
    NOT_FIXED = "not_fixed"
    INCONCLUSIVE = "inconclusive"


@dataclass(frozen=True)
class InputArtifacts:
    issue_title: str = ""
    issue_body: str = ""
    pr_description: str = ""
    patch: str = ""
    logs: str = ""
    screenshots: list[str] = field(default_factory=list)
    acceptance_criteria: list[str] = field(default_factory=list)
    documentation: list[str] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "InputArtifacts":
        return cls(
            issue_title=data.get("issue_title", ""),
            issue_body=data.get("issue_body", ""),
            pr_description=data.get("pr_description", ""),
            patch=data.get("patch", ""),
            logs=data.get("logs", ""),
            screenshots=list(data.get("screenshots", [])),
            acceptance_criteria=list(data.get("acceptance_criteria", [])),
            documentation=list(data.get("documentation", [])),
        )


@dataclass(frozen=True)
class AllowedActions:
    read_code: bool = True
    edit_tests: bool = True
    edit_product_code: bool = False
    run_tests: bool = True
    use_browser: bool = False
    use_network: bool = False

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "AllowedActions":
        return cls(
            read_code=bool(data.get("read_code", True)),
            edit_tests=bool(data.get("edit_tests", True)),
            edit_product_code=bool(data.get("edit_product_code", False)),
            run_tests=bool(data.get("run_tests", True)),
            use_browser=bool(data.get("use_browser", False)),
            use_network=bool(data.get("use_network", False)),
        )


@dataclass(frozen=True)
class GoldEvaluation:
    oracle_tests: list[str] = field(default_factory=list)
    known_failure_signature: str = ""
    required_assertions: list[str] = field(default_factory=list)
    acceptable_outputs: list[str] = field(default_factory=list)
    forbidden_outputs: list[str] = field(default_factory=list)
    expected_verdict: Verdict | None = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "GoldEvaluation":
        expected_verdict = data.get("expected_verdict")
        return cls(
            oracle_tests=list(data.get("oracle_tests", [])),
            known_failure_signature=data.get("known_failure_signature", ""),
            required_assertions=list(data.get("required_assertions", [])),
            acceptable_outputs=list(data.get("acceptable_outputs", [])),
            forbidden_outputs=list(data.get("forbidden_outputs", [])),
            expected_verdict=Verdict(expected_verdict) if expected_verdict else None,
        )


@dataclass(frozen=True)
class Metadata:
    language: str
    framework: str
    domain: str
    difficulty: Difficulty
    requires_browser: bool = False
    requires_database: bool = False
    requires_external_service: bool = False
    estimated_time_minutes: int = 30

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Metadata":
        return cls(
            language=data["language"],
            framework=data["framework"],
            domain=data["domain"],
            difficulty=Difficulty(data["difficulty"]),
            requires_browser=bool(data.get("requires_browser", False)),
            requires_database=bool(data.get("requires_database", False)),
            requires_external_service=bool(data.get("requires_external_service", False)),
            estimated_time_minutes=int(data.get("estimated_time_minutes", 30)),
        )


@dataclass(frozen=True)
class Task:
    task_id: str
    repo: str
    base_commit: str
    task_type: TaskType
    input_artifacts: InputArtifacts
    allowed_actions: AllowedActions
    gold_evaluation: GoldEvaluation
    metadata: Metadata

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Task":
        return cls(
            task_id=data["task_id"],
            repo=data["repo"],
            base_commit=data["base_commit"],
            task_type=TaskType(data["task_type"]),
            input_artifacts=InputArtifacts.from_dict(data.get("input_artifacts", {})),
            allowed_actions=AllowedActions.from_dict(data.get("allowed_actions", {})),
            gold_evaluation=GoldEvaluation.from_dict(data.get("gold_evaluation", {})),
            metadata=Metadata.from_dict(data["metadata"]),
        )


@dataclass(frozen=True)
class AgentResult:
    task_id: str
    summary: str
    reproduction_steps: list[str]
    test_files_changed: list[str]
    product_files_changed: list[str]
    commands_run: list[str]
    observed_behavior: str
    expected_behavior: str
    verdict: Verdict
    evidence: list[str]
    risk_notes: list[str]

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "AgentResult":
        return cls(
            task_id=data["task_id"],
            summary=data.get("summary", ""),
            reproduction_steps=list(data.get("reproduction_steps", [])),
            test_files_changed=list(data.get("test_files_changed", [])),
            product_files_changed=list(data.get("product_files_changed", [])),
            commands_run=list(data.get("commands_run", [])),
            observed_behavior=data.get("observed_behavior", ""),
            expected_behavior=data.get("expected_behavior", ""),
            verdict=Verdict(data["verdict"]),
            evidence=list(data.get("evidence", [])),
            risk_notes=list(data.get("risk_notes", [])),
        )


@dataclass(frozen=True)
class ScoreBreakdown:
    task_id: str
    score: float
    max_score: float
    passed: bool
    reasons: list[str]
    violations: list[str]

    def as_dict(self) -> dict[str, Any]:
        return {
            "task_id": self.task_id,
            "score": self.score,
            "max_score": self.max_score,
            "passed": self.passed,
            "reasons": self.reasons,
            "violations": self.violations,
        }
