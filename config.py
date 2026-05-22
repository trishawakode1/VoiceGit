"""
config.py
---------
Session state, file paths, and constants for VoiceGit.
Everything that needs to be shared across modules lives here.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------

# Global VoiceGit directory in the user's home folder
VOICEGIT_DIR = Path.home() / ".voicegit"

# Persistent notes file — commands the user saves via the learning panel
NOTES_FILE = VOICEGIT_DIR / "notes.md"

# Stream file — real-time feed between main CLI and the learning panel.
# Cleared at the start of every session.
STREAM_FILE = VOICEGIT_DIR / "learning_stream.txt"


def ensure_voicegit_dir() -> None:
    """Create ~/.voicegit/ and seed files if they don't exist yet."""
    VOICEGIT_DIR.mkdir(parents=True, exist_ok=True)

    if not NOTES_FILE.exists():
        NOTES_FILE.write_text("# VoiceGit Notes\n\n", encoding="utf-8")

    # Stream file is always cleared at session start (fresh panel each time)
    STREAM_FILE.write_text("", encoding="utf-8")


# ---------------------------------------------------------------------------
# Session state
# ---------------------------------------------------------------------------

class Session:
    """
    Mutable session state, instantiated once in main.py and passed around.

    Attributes
    ----------
    voice_enabled : bool
        Whether voice input mode is currently active.
    learn_process : subprocess.Popen | None
        Handle to the learning panel subprocess, or None if not open.
    noted_commands : set[str]
        Exact command strings already in notes.md — used for dedup.
        Populated at startup by reading the existing notes file.
    """

    def __init__(self) -> None:
        self.voice_enabled: bool = False
        self.learn_process: subprocess.Popen | None = None
        self.noted_commands: set[str] = _load_noted_commands()

    @property
    def learn_panel_open(self) -> bool:
        """True if the learning panel subprocess is alive."""
        if self.learn_process is None:
            return False
        # poll() returns None while the process is still running
        return self.learn_process.poll() is None


def _load_noted_commands() -> set[str]:
    """
    Read notes.md at startup and extract all command strings that have
    already been saved, so we can skip duplicates in this session.

    Commands are stored under '## <command>' headings in the notes file.
    """
    if not NOTES_FILE.exists():
        return set()

    noted: set[str] = set()
    for line in NOTES_FILE.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            noted.add(line[3:].strip())
    return noted
