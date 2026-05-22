"""
learn_window.py
---------------
The VoiceGit learning panel — a Tkinter window that tails the stream file
and renders command entries in real time.

Each entry is displayed with:
  - Commands in bold/green
  - Explanation in normal text
  - Warning in amber (if present)
  - A "Save to Notes" button that appends the entry to ~/.voicegit/notes.md

Run directly:  python learn_window.py
Or spawned as a subprocess by commands.py via:  voicegit learn
"""

from __future__ import annotations

from pathlib import Path
import tkinter as tk
from tkinter.scrolledtext import ScrolledText
from tkinter import messagebox
from datetime import datetime

# Resolve STREAM_FILE with a fallback chain so the file works both as part
# of the package and when run standalone.
try:
    from learning import STREAM_FILE
    from config import NOTES_FILE
except ImportError:
    _HERE = Path(__file__).resolve().parent
    STREAM_FILE = Path.home() / ".voicegit" / "learning_stream.txt"
    NOTES_FILE = Path.home() / ".voicegit" / "notes.md"

ENTRY_SEPARATOR = "─" * 60


# ---------------------------------------------------------------------------
# Notes helpers
# ---------------------------------------------------------------------------

def _load_noted_commands() -> set[str]:
    """Return the set of command strings already saved in notes.md."""
    if not NOTES_FILE.exists():
        return set()
    noted: set[str] = set()
    for line in NOTES_FILE.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            noted.add(line[3:].strip())
    return noted


def _save_to_notes(commands: list[str], explanation: str, noted: set[str]) -> str:
    """
    Append new (unseen) commands to notes.md.
    Returns a status message to display to the user.
    """
    NOTES_FILE.parent.mkdir(parents=True, exist_ok=True)
    if not NOTES_FILE.exists():
        NOTES_FILE.write_text("# VoiceGit Notes\n\n", encoding="utf-8")

    saved, skipped = [], []
    with NOTES_FILE.open("a", encoding="utf-8") as fh:
        for cmd in commands:
            if cmd in noted:
                skipped.append(cmd)
            else:
                fh.write(f"## {cmd}\n{explanation}\n\n---\n\n")
                noted.add(cmd)
                saved.append(cmd)

    if saved and skipped:
        return f"Saved {len(saved)} command(s). {len(skipped)} already in notes."
    elif saved:
        return f"Saved {len(saved)} command(s) to notes."
    else:
        return "All commands already in notes — nothing new to save."


# ---------------------------------------------------------------------------
# Entry parser
# ---------------------------------------------------------------------------

def _parse_entry(block: str) -> dict | None:
    """
    Parse a raw text block from the stream file into a structured dict.
    Returns None if the block is empty or malformed.

    Expected format:
        COMMANDS:
          git add .
        EXPLANATION:
          ...
        ⚠ WARNING:   (optional)
          ...
    """
    lines = block.strip().splitlines()
    if not lines:
        return None

    commands, explanation_lines, warning_lines = [], [], []
    section = None

    for line in lines:
        if line.strip() == "COMMANDS:":
            section = "commands"
        elif line.strip() == "EXPLANATION:":
            section = "explanation"
        elif line.strip() == "⚠ WARNING:":
            section = "warning"
        elif section == "commands" and line.startswith("  "):
            commands.append(line.strip())
        elif section == "explanation" and line.startswith("  "):
            explanation_lines.append(line.strip())
        elif section == "warning" and line.startswith("  "):
            warning_lines.append(line.strip())

    if not commands:
        return None

    return {
        "commands": commands,
        "explanation": " ".join(explanation_lines),
        "warning": " ".join(warning_lines) if warning_lines else None,
    }


# ---------------------------------------------------------------------------
# Main window
# ---------------------------------------------------------------------------

def main() -> None:
    STREAM_FILE.parent.mkdir(parents=True, exist_ok=True)
    STREAM_FILE.touch(exist_ok=True)

    noted = _load_noted_commands()

    # ── Root window ──────────────────────────────────────────────────────
    root = tk.Tk()
    root.title("VoiceGit — Learning Panel")
    root.geometry("720x500")
    root.configure(bg="#1e1e2e")
    root.attributes("-topmost", True)
    root.lift()
    root.focus_force()

    # ── Header ───────────────────────────────────────────────────────────
    header = tk.Label(
        root,
        text="VoiceGit Learning Panel",
        bg="#1e1e2e",
        fg="#cdd6f4",
        font=("Helvetica", 13, "bold"),
        pady=8,
    )
    header.pack(fill="x")

    subtitle = tk.Label(
        root,
        text="Commands and explanations appear here as you run them.",
        bg="#1e1e2e",
        fg="#6c7086",
        font=("Helvetica", 9),
    )
    subtitle.pack(fill="x")

    # ── Scrollable content frame ─────────────────────────────────────────
    canvas = tk.Canvas(root, bg="#1e1e2e", highlightthickness=0)
    scrollbar = tk.Scrollbar(root, orient="vertical", command=canvas.yview)
    canvas.configure(yscrollcommand=scrollbar.set)

    scrollbar.pack(side="right", fill="y")
    canvas.pack(side="left", fill="both", expand=True, padx=8, pady=8)

    content_frame = tk.Frame(canvas, bg="#1e1e2e")
    content_window = canvas.create_window((0, 0), window=content_frame, anchor="nw")

    def on_frame_configure(event):
        canvas.configure(scrollregion=canvas.bbox("all"))

    def on_canvas_configure(event):
        canvas.itemconfig(content_window, width=event.width)

    content_frame.bind("<Configure>", on_frame_configure)
    canvas.bind("<Configure>", on_canvas_configure)

    # ── Placeholder label ─────────────────────────────────────────────────
    placeholder = tk.Label(
        content_frame,
        text="Run a git command to see its explanation here...",
        bg="#1e1e2e",
        fg="#6c7086",
        font=("Helvetica", 10, "italic"),
        pady=20,
    )
    placeholder.pack(anchor="w", padx=8)

    entries_rendered = 0  # track how many entries have been added to the UI

    def render_entry(entry: dict) -> None:
        """Add a single parsed entry as a card in the content frame."""
        nonlocal entries_rendered

        # Remove placeholder on first real entry
        if entries_rendered == 0:
            placeholder.pack_forget()

        entries_rendered += 1

        card = tk.Frame(content_frame, bg="#313244", pady=8, padx=10)
        card.pack(fill="x", padx=4, pady=(0, 8))

        # Commands section
        tk.Label(
            card, text="COMMANDS", bg="#313244", fg="#89b4fa",
            font=("Courier", 8, "bold"), anchor="w",
        ).pack(fill="x")

        for cmd in entry["commands"]:
            tk.Label(
                card, text=f"  {cmd}", bg="#313244", fg="#a6e3a1",
                font=("Courier", 10, "bold"), anchor="w",
            ).pack(fill="x")

        tk.Frame(card, bg="#45475a", height=1).pack(fill="x", pady=4)

        # Explanation section
        tk.Label(
            card, text="EXPLANATION", bg="#313244", fg="#89b4fa",
            font=("Courier", 8, "bold"), anchor="w",
        ).pack(fill="x")

        tk.Label(
            card, text=entry["explanation"], bg="#313244", fg="#cdd6f4",
            font=("Helvetica", 10), anchor="w", wraplength=640, justify="left",
        ).pack(fill="x", pady=(2, 4))

        # Warning section (optional)
        if entry.get("warning"):
            tk.Frame(card, bg="#45475a", height=1).pack(fill="x", pady=2)
            tk.Label(
                card, text=f"⚠  {entry['warning']}", bg="#313244", fg="#fab387",
                font=("Helvetica", 9, "italic"), anchor="w", wraplength=640, justify="left",
            ).pack(fill="x", pady=(2, 4))

        # Save to Notes button
        def make_save_handler(e=entry):
            def handler():
                msg = _save_to_notes(e["commands"], e["explanation"], noted)
                messagebox.showinfo("VoiceGit Notes", msg, parent=root)
            return handler

        tk.Button(
            card,
            text="Save to Notes",
            command=make_save_handler(),
            bg="#45475a",
            fg="#cdd6f4",
            relief="flat",
            font=("Helvetica", 9),
            cursor="hand2",
            padx=8,
            pady=3,
        ).pack(anchor="e", pady=(4, 0))

        # Auto-scroll to bottom
        root.after(50, lambda: canvas.yview_moveto(1.0))

    # ── Stream file polling ───────────────────────────────────────────────
    stream = STREAM_FILE.open("r", encoding="utf-8")
    stream.seek(0, 2)   # tail — only show entries added after panel opens

    buffer = ""

    def poll_stream() -> None:
        nonlocal buffer
        chunk = stream.read()
        if chunk:
            buffer += chunk
            # Split on the separator; each complete block is one entry
            while ENTRY_SEPARATOR in buffer:
                block, buffer = buffer.split(ENTRY_SEPARATOR, 1)
                entry = _parse_entry(block)
                if entry:
                    render_entry(entry)
        root.after(300, poll_stream)

    # ── Window close ─────────────────────────────────────────────────────
    def on_close() -> None:
        try:
            stream.close()
        except Exception:
            pass
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", on_close)

    poll_stream()
    root.mainloop()


if __name__ == "__main__":
    main()
