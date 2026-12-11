from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import subprocess

from qabench.models import Task
from qabench.prompting import render_agent_prompt


@dataclass(frozen=True)
class HarnessPlan:
    task_id: str
    checkout_dir: Path
    steps: list[str]


def build_harness_plan(task: Task, workspace: Path) -> HarnessPlan:
    """Return the deterministic steps a full runner should execute for a task.

    This module is intentionally a plan builder for now. Real leaderboard execution
    should add Docker isolation, dependency caching, timeouts, and hidden oracle
    mounting around these steps.
    """
    checkout_dir = workspace / task.task_id / "repo"
    steps = [
        f"git clone https://github.com/{task.repo}.git {checkout_dir}",
        f"git -C {checkout_dir} checkout {task.base_commit}",
        "install dependencies using the task-specific setup adapter",
        "run baseline tests and capture logs",
    ]
    if task.input_artifacts.patch:
        steps.append("apply provided patch for fix-verification task")
    steps.extend(
        [
            "run agent with rendered task prompt",
            "capture changed files, commands, logs, screenshots, and JSON result",
            "run hidden oracle tests",
            "score structured result and oracle agreement",
        ]
    )
    return HarnessPlan(task_id=task.task_id, checkout_dir=checkout_dir, steps=steps)


def materialize_task(task: Task, workspace: Path) -> HarnessPlan:
    """Clone a task repo, check out the pinned commit, and write the agent prompt.

    This is the local, non-Docker starter path. Leaderboard infrastructure should
    wrap this operation in an isolated sandbox and mount hidden oracles separately.
    """
    plan = build_harness_plan(task, workspace)
    task_dir = workspace / task.task_id
    prompt_path = task_dir / "prompt.txt"
    task_dir.mkdir(parents=True, exist_ok=True)

    if plan.checkout_dir.exists():
        raise FileExistsError(f"checkout already exists: {plan.checkout_dir}")

    _run(["git", "clone", f"https://github.com/{task.repo}.git", str(plan.checkout_dir)])
    _run(["git", "-C", str(plan.checkout_dir), "checkout", task.base_commit])

    if task.input_artifacts.patch:
        patch = subprocess.run(
            ["git", "-C", str(plan.checkout_dir), "apply", "--whitespace=nowarn", "-"],
            input=task.input_artifacts.patch,
            text=True,
            capture_output=True,
            check=False,
        )
        if patch.returncode != 0:
            raise RuntimeError(f"failed to apply task patch: {patch.stderr.strip()}")

    prompt_path.write_text(render_agent_prompt(task), encoding="utf-8")
    return plan


def _run(command: list[str]) -> None:
    completed = subprocess.run(command, text=True, capture_output=True, check=False)
    if completed.returncode != 0:
        rendered = " ".join(command)
        raise RuntimeError(f"command failed: {rendered}\n{completed.stderr.strip()}")
