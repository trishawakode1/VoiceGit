"""
git_context.py
--------------
Two responsibilities:
  1. Fetch current repo context (git status + branch) to pass to the LLM.
  2. Execute confirmed git commands sequentially, stopping on first failure.
"""

from __future__ import annotations

import subprocess
from dataclasses import dataclass


# ---------------------------------------------------------------------------
# Repo context
# ---------------------------------------------------------------------------

@dataclass
class RepoContext:
    """Snapshot of the current git repo state."""
    branch: str
    status: str
    is_git_repo: bool


def get_repo_context() -> RepoContext:
    """
    Runs `git branch` and `git status` in the current directory and returns
    a RepoContext. If we're not inside a git repo, is_git_repo=False and
    the LLM will be told so.
    """
    branch = _run("git rev-parse --abbrev-ref HEAD")
    if branch is None:
        # Not a git repo, or git isn't installed
        return RepoContext(branch="", status="", is_git_repo=False)

    status = _run("git status") or ""
    return RepoContext(branch=branch.strip(), status=status.strip(), is_git_repo=True)


# ---------------------------------------------------------------------------
# Command execution
# ---------------------------------------------------------------------------

@dataclass
class ExecutionResult:
    """Result of running one or more git commands sequentially."""
    success: bool
    outputs: list[str]          # stdout/stderr per command
    failed_command: str | None  # the command that failed, if any


def execute_commands(commands: list[str]) -> ExecutionResult:
    """
    Run each command in order. Stop immediately if any command fails.
    Returns an ExecutionResult summarising what happened.
    """
    import os, sys
    env = os.environ.copy()
    if sys.platform == "win32":
        extra = [
            r"C:\Program Files\Git\bin",
            r"C:\Program Files\Git\cmd",
            r"C:\Program Files (x86)\Git\bin",
        ]
        env["PATH"] = os.pathsep.join(extra) + os.pathsep + env.get("PATH", "")

    outputs: list[str] = []

    for cmd in commands:
        result = subprocess.run(
            cmd,
            shell=True,
            capture_output=True,
            text=True,
            env=env,
        )
        combined = (result.stdout + result.stderr).strip()
        outputs.append(f"$ {cmd}\n{combined}" if combined else f"$ {cmd}")

        if result.returncode != 0:
            return ExecutionResult(
                success=False,
                outputs=outputs,
                failed_command=cmd,
            )

    return ExecutionResult(success=True, outputs=outputs, failed_command=None)


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _run(cmd: str) -> str | None:
    """Run a shell command and return stdout, or None on failure."""
    import os, sys
    env = os.environ.copy()

    # On Windows, Git is often not in the PATH that subprocess sees.
    # Add the two most common Git installation locations as a fallback.
    if sys.platform == "win32":
        extra = [
            r"C:\Program Files\Git\bin",
            r"C:\Program Files\Git\cmd",
            r"C:\Program Files (x86)\Git\bin",
        ]
        env["PATH"] = os.pathsep.join(extra) + os.pathsep + env.get("PATH", "")

    try:
        result = subprocess.run(
            cmd,
            shell=True,
            capture_output=True,
            text=True,
            env=env,
        )
        return result.stdout if result.returncode == 0 else None
    except Exception:
        return None