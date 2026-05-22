"""
llm.py
------
Sends the user's natural language request + repo context to GPT-4o-mini
and parses the structured JSON response.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field

from openai import OpenAI

from git_context import RepoContext


# ---------------------------------------------------------------------------
# Response dataclass
# ---------------------------------------------------------------------------

@dataclass
class LLMResponse:
    """
    Parsed response from the LLM.

    Exactly one of `commands` or `error` will be populated.
    `warning` is set only for destructive operations.
    """
    commands: list[str] = field(default_factory=list)
    explanation: str = ""
    warning: str | None = None
    error: str | None = None   # populated when the request isn't a git task


# ---------------------------------------------------------------------------
# System prompt
# ---------------------------------------------------------------------------

SYSTEM_PROMPT = """\
You are VoiceGit, a helper that translates natural language into git commands.

Rules:
- Respond ONLY with a JSON object. No prose, no markdown, no code fences.
- For valid git requests use this exact schema:
  {
    "commands": ["git ...", "git ..."],
    "explanation": "Plain English explanation of what these commands do.",
    "warning": "Non-null only for destructive operations like force push, reset --hard, rebase, clean -fd. Otherwise null."
  }
- For anything that is not a git task respond with:
  { "error": "Brief message explaining you can only help with git commands." }
- Never include shell commands that are not git commands (no rm, no curl, etc.).
- Keep explanations concise — two to four sentences at most.
"""


# ---------------------------------------------------------------------------
# Main function
# ---------------------------------------------------------------------------

def translate(user_request: str, context: RepoContext) -> LLMResponse:
    """
    Send user_request + repo context to GPT-4o-mini and return a parsed
    LLMResponse. Raises RuntimeError if the API key is missing or the
    response cannot be parsed.
    """
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError(
            "OPENAI_API_KEY environment variable is not set.\n"
            "Export it before running VoiceGit:  export OPENAI_API_KEY=sk-..."
        )

    client = OpenAI(api_key=api_key)

    user_message = _build_user_message(user_request, context)

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        max_tokens=512,
        response_format={"type": "json_object"},  # guarantees valid JSON back
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_message},
        ],
    )

    raw = response.choices[0].message.content.strip()
    return _parse(raw)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _build_user_message(request: str, context: RepoContext) -> str:
    if not context.is_git_repo:
        repo_info = "Note: the current directory is NOT a git repository."
    else:
        repo_info = (
            f"Current branch: {context.branch}\n\n"
            f"Git status:\n{context.status}"
        )

    return f"{repo_info}\n\nUser request: {request}"


def _parse(raw: str) -> LLMResponse:
    """Parse the raw JSON string from the LLM into an LLMResponse."""
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return LLMResponse(error=f"Could not parse LLM response: {raw[:200]}")

    if "error" in data:
        return LLMResponse(error=data["error"])

    return LLMResponse(
        commands=data.get("commands", []),
        explanation=data.get("explanation", ""),
        warning=data.get("warning") or None,
    )