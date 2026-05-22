# VoiceGit

Git in plain English — type or speak what you want, VoiceGit figures out the commands.

---

## Setup

### 1. Clone / download the project

```bash
cd voicegit
```

### 2. Create a virtual environment (recommended)

```bash
python -m venv .venv
source .venv/bin/activate      # Mac/Linux
.venv\Scripts\activate         # Windows
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Install ffmpeg (required for voice input)

```bash
# Mac
brew install ffmpeg

# Ubuntu / Debian
sudo apt install ffmpeg

# Windows — download from https://ffmpeg.org and add to PATH
```

> Voice input is optional. If you skip ffmpeg you can still use VoiceGit in text mode.

### 5. Set your Anthropic API key

```bash
export ANTHROPIC_API_KEY=sk-ant-...        # Mac/Linux
set ANTHROPIC_API_KEY=sk-ant-...           # Windows CMD
$env:ANTHROPIC_API_KEY="sk-ant-..."        # Windows PowerShell
```

---

## Running VoiceGit

```bash
python main.py
```

Navigate to a git repository first — VoiceGit reads your repo state to give accurate commands.

---

## Commands

| Command | What it does |
|---|---|
| `help` | Show the help guide |
| `voice on` | Switch to voice input |
| `voice off` | Switch back to text input |
| `learn` | Open the Learning Panel |
| `learn close` | Close the Learning Panel |
| `exit` / `quit` | Quit VoiceGit |

Everything else is sent to the LLM as a natural language git request.

---

## How it works

1. You type (or speak) what you want: *"undo my last commit"*
2. VoiceGit reads your current branch and git status
3. Claude Haiku translates your request into exact git commands
4. You see the commands and a plain-English explanation
5. Confirm with `y` to run, `n` to cancel
6. If the Learning Panel is open, the explanation appears there in real time

---

## Files created by VoiceGit

| Path | Purpose |
|---|---|
| `~/.voicegit/notes.md` | Commands you save via the Learning Panel |
| `~/.voicegit/learning_stream.txt` | Real-time feed for the Learning Panel (cleared each session) |

---

## Project structure

```
voicegit/
├── main.py          # Entry point and REPL loop
├── commands.py      # Built-in command handlers
├── git_context.py   # Fetches git state, runs commands
├── llm.py           # Anthropic API call and response parsing
├── voice.py         # Mic recording and Whisper transcription
├── learning.py      # Writes entries to the stream file
├── learn_window.py  # Tkinter learning panel
├── config.py        # Paths and session state
└── requirements.txt
```
