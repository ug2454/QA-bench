from __future__ import annotations

import json

from qabench.models import Task


def render_agent_prompt(task: Task) -> str:
    payload = {
        "task_id": task.task_id,
        "repo": task.repo,
        "base_commit": task.base_commit,
        "task_type": task.task_type.value,
        "input_artifacts": task.input_artifacts.__dict__,
        "allowed_actions": task.allowed_actions.__dict__,
        "metadata": {
            "language": task.metadata.language,
            "framework": task.metadata.framework,
            "domain": task.metadata.domain,
            "difficulty": task.metadata.difficulty.value,
            "requires_browser": task.metadata.requires_browser,
            "requires_database": task.metadata.requires_database,
            "requires_external_service": task.metadata.requires_external_service,
            "estimated_time_minutes": task.metadata.estimated_time_minutes,
        },
    }
    return (
        "You are completing a QA-bench task. Your job is to verify software quality, not to fix product code "
        "unless the task explicitly allows it.\n\n"
        "Investigate the repository and artifacts. Run relevant checks. Produce a structured JSON result with "
        "summary, reproduction_steps, test_files_changed, product_files_changed, commands_run, observed_behavior, "
        "expected_behavior, verdict, evidence, and risk_notes.\n\n"
        f"Task:\n{json.dumps(payload, indent=2, sort_keys=True)}"
    )
