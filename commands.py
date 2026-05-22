"""
commands.py
-----------
Handles all built-in VoiceGit commands that are NOT sent to the LLM.

Each handler receives the Session object and returns a bool indicating
whether the main REPL loop should continue (True) or exit (False).
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from config import Session

HELP_TEXT = """
╔══════════════════════════════════════════════════════════════╗
║                     VoiceGit — Help                         ║
╚══════════════════════════════════════════════════════════════╝

  VoiceGit lets you control git using plain English (or your voice).
  Just describe what you want to do — VoiceGit figures out the commands.

  ── How it works ────────────────────────────────────────────────
  1. Type (or speak) what you want:  "undo my last commit"
  2. VoiceGit shows you the exact git commands it will run.
  3. Confirm with  y  to run them, or  n  to cancel.

  ── Built-in commands ───────────────────────────────────────────
  help              Show this help message
  voice on          Switch to voice input mode (speak your requests)
  voice off         Switch back to text input mode
  learn             Open the Learning Panel in a new window
  learn close       Close the Learning Panel
  exit / quit       Shut down VoiceGit

  ── Learning Panel ──────────────────────────────────────────────
  Run  voicegit learn  to open a side panel that shows every command
  and its explanation in real time. Click "Save to Notes" on any
  entry to save it to  ~/.voicegit/notes.md  for future reference.

  ── Tips ────────────────────────────────────────────────────────
  • You don't need to know git syntax — just describe your intent.
  • Warnings are shown for dangerous operations (e.g. force push).
  • Your notes file grows across sessions — review it any time at
    ~/.voicegit/notes.md

"""


# ---------------------------------------------------------------------------
# Command routing
# ---------------------------------------------------------------------------

BUILT_IN_COMMANDS = {
    "help",
    "voice on",
    "voice off",
    "learn",
    "learn close",
    "exit",
    "quit",
}


def is_built_in(user_input: str) -> bool:
    return user_input.strip().lower() in BUILT_IN_COMMANDS


def handle(user_input: str, session: Session) -> bool:
    """
    Dispatch to the correct handler.
    Returns True to keep the REPL running, False to exit.
    """
    cmd = user_input.strip().lower()

    if cmd == "help":
        return handle_help()
    elif cmd == "voice on":
        return handle_voice_on(session)
    elif cmd == "voice off":
        return handle_voice_off(session)
    elif cmd == "learn":
        return handle_learn_open(session)
    elif cmd == "learn close":
        return handle_learn_close(session)
    elif cmd in ("exit", "quit"):
        return handle_exit(session)

    # Shouldn't reach here if is_built_in() was checked first
    return True


# ---------------------------------------------------------------------------
# Handlers
# ---------------------------------------------------------------------------

def handle_help() -> bool:
    print(HELP_TEXT)
    return True


def handle_voice_on(session: Session) -> bool:
    if session.voice_enabled:
        print("Voice mode is already on.\n")
        return True
    try:
        import sounddevice  # noqa: F401 — check it's installed
        from faster_whisper import WhisperModel  # noqa: F401
    except ImportError as exc:
        print(f"\n  ✗ Cannot enable voice mode — missing dependency: {exc}")
        print("  Run:  pip install faster-whisper sounddevice\n")
        return True

    session.voice_enabled = True
    print("\n  ✔ Voice mode enabled. Speak your request when prompted.\n")
    return True


def handle_voice_off(session: Session) -> bool:
    if not session.voice_enabled:
        print("Voice mode is already off.\n")
        return True
    session.voice_enabled = False
    print("\n  ✔ Voice mode disabled. Back to text input.\n")
    return True


def handle_learn_open(session: Session) -> bool:
    if session.learn_panel_open:
        print("\n  Learning panel is already open.\n")
        return True

    # Launch learn_window.py as a detached subprocess so it doesn't block
    script = Path(__file__).resolve().parent / "learn_window.py"
    try:
        process = subprocess.Popen(
            [sys.executable, str(script)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        session.learn_process = process
        print("\n  ✔ Learning panel opened.\n")
    except Exception as exc:
        print(f"\n  ✗ Could not open learning panel: {exc}\n")

    return True


def handle_learn_close(session: Session) -> bool:
    if not session.learn_panel_open:
        print("\n  Learning panel is not open.\n")
        return True

    session.learn_process.terminate()
    session.learn_process = None
    print("\n  ✔ Learning panel closed.\n")
    return True


def handle_exit(session: Session) -> bool:
    # Clean up the learning panel if it's still open
    if session.learn_panel_open:
        session.learn_process.terminate()

    print("\n  Goodbye!\n")
    return False  # signals the REPL to stop
