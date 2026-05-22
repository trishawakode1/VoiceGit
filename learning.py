"""
learning.py
-----------
Writes command entries to the stream file that the learning panel tails.

Each entry is a self-contained block of text that the Tkinter panel reads
and renders. A separator line is written between entries so the panel can
visually distinguish them.

The STREAM_FILE path is imported by learn_window.py — both modules must
agree on the same path, which is why it lives in config.py and is
re-exported here for convenience.
"""

from __future__ import annotations

from config import STREAM_FILE

# Re-export so learn_window.py can do: from learning import STREAM_FILE
__all__ = ["STREAM_FILE", "write_entry"]

# Delimiter written between entries in the stream file.
# The Tkinter panel uses this to visually separate entries.
ENTRY_SEPARATOR = "\n" + "─" * 60 + "\n"


def write_entry(commands: list[str], explanation: str, warning: str | None = None) -> None:
    """
    Append a formatted entry to the stream file.

    The learning panel polls this file and renders new content in real time.

    Format written to the stream:
        COMMANDS:
          git add .
          git commit -m "message"

        EXPLANATION:
          Stages all changes and creates a commit...

        ⚠ WARNING:  (only if warning is set)
          This is a destructive operation...

        ────────────────────────────────────────
    """
    lines: list[str] = []

    lines.append("COMMANDS:")
    for cmd in commands:
        lines.append(f"  {cmd}")

    lines.append("")
    lines.append("EXPLANATION:")
    lines.append(f"  {explanation}")

    if warning:
        lines.append("")
        lines.append(f"⚠ WARNING:")
        lines.append(f"  {warning}")

    block = "\n".join(lines) + ENTRY_SEPARATOR

    with STREAM_FILE.open("a", encoding="utf-8") as fh:
        fh.write(block)
