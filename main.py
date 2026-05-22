"""
main.py
-------
Entry point for VoiceGit.

Runs a simple REPL loop:
  1. Get input from the user (text or voice)
  2. Route built-in commands to commands.py
  3. Send everything else to the LLM
  4. Show commands + explanation, prompt for confirmation
  5. Execute on confirm, write to learning stream
"""

from __future__ import annotations

import sys

from dotenv import load_dotenv
load_dotenv()

from config import Session, ensure_voicegit_dir
import commands as cmd_handler
from git_context import get_repo_context, execute_commands
from llm import translate
from learning import write_entry

BANNER = """
╔══════════════════════════════════════════════════════════════╗
║              VoiceGit — Git in plain English                 ║
║         Type  help  to get started,  exit  to quit.          ║
╚══════════════════════════════════════════════════════════════╝
"""


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main() -> None:
    ensure_voicegit_dir()

    session = Session()
    print(BANNER)

    while True:
        try:
            user_input = get_input(session)
        except (KeyboardInterrupt, EOFError):
            cmd_handler.handle_exit(session)
            break

        user_input = user_input.strip()
        if not user_input:
            continue

        # ── Built-in command ─────────────────────────────────────────────
        if cmd_handler.is_built_in(user_input):
            keep_going = cmd_handler.handle(user_input, session)
            if not keep_going:
                break
            continue

        # ── Natural language git request → LLM ───────────────────────────
        process_git_request(user_input, session)


# ---------------------------------------------------------------------------
# Input
# ---------------------------------------------------------------------------

def get_input(session: Session) -> str:
    """Return a line of input — from mic if voice mode is on, else text."""
    if session.voice_enabled:
        print("\n  🎙  Voice mode — press Enter to record, or type a command: ", end="", flush=True)
        # If the user just hits Enter we record; if they type something we use that
        peeked = input()
        if peeked.strip():
            return peeked  # they typed a built-in command, use it directly
        # Empty Enter → record
        try:
            from voice import record_and_transcribe
            text = record_and_transcribe()
            print(f"  Heard: \"{text}\"\n")
            return text
        except Exception as exc:
            print(f"\n  ✗ Voice error: {exc}\n")
            return ""
    else:
        try:
            return input("\nvoicegit> ")
        except (KeyboardInterrupt, EOFError):
            raise


# ---------------------------------------------------------------------------
# LLM request flow
# ---------------------------------------------------------------------------

def process_git_request(user_input: str, session: Session) -> None:
    """Translate user request → show commands → confirm → execute."""

    # 1. Fetch repo context
    context = get_repo_context()
    if not context.is_git_repo:
        print("\n  ⚠  The current directory is not a git repository.")
        print("     Navigate to a git repo and try again.\n")
        # We still send to LLM — it will handle the no-repo case gracefully
        # (e.g. if the user asks "how do I init a repo")

    # 2. Call LLM
    print("\n  Thinking...", end="", flush=True)
    try:
        response = translate(user_input, context)
    except RuntimeError as exc:
        print(f"\r  ✗ {exc}\n")
        return

    print("\r", end="")  # clear "Thinking..." line

    # 3. Handle LLM error (non-git request, etc.)
    if response.error:
        print(f"\n  ✗ {response.error}\n")
        return

    # 4. Display the proposed commands
    _display_response(response)

    # 5. Confirm
    try:
        confirm = input("  Run these commands? (y/n): ").strip().lower()
    except (KeyboardInterrupt, EOFError):
        print("\n  Cancelled.\n")
        return

    if confirm != "y":
        print("  Cancelled.\n")
        return

    # 6. Execute
    result = execute_commands(response.commands)
    _display_execution_result(result)

    # 7. Write to learning stream (only on success)
    if result.success:
        write_entry(response.commands, response.explanation, response.warning)


# ---------------------------------------------------------------------------
# Display helpers
# ---------------------------------------------------------------------------

def _display_response(response) -> None:
    print()
    print("  ┌─ Commands " + "─" * 48)
    for cmd in response.commands:
        print(f"  │  {cmd}")
    print("  └" + "─" * 59)

    print()
    print(f"  What this does: {response.explanation}")

    if response.warning:
        print()
        print(f"  ⚠  WARNING: {response.warning}")

    print()


def _display_execution_result(result) -> None:
    print()
    for output in result.outputs:
        for line in output.splitlines():
            print(f"  {line}")
    print()

    if result.success:
        print("  ✔ Done.\n")
    else:
        print(f"  ✗ Failed on: {result.failed_command}")
        print("    Stopped. No further commands were run.\n")


# ---------------------------------------------------------------------------

if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"\nUnexpected error: {exc}", file=sys.stderr)
        sys.exit(1)
