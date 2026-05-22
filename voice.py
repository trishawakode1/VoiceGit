"""
voice.py
--------
Records audio from the microphone until the user stops speaking
(silence detection), then transcribes it using faster-whisper.

The Whisper model is loaded once at first use and reused across calls
to avoid the startup cost on every recording.
"""

from __future__ import annotations

import tempfile
import wave
from pathlib import Path

import numpy as np
import sounddevice as sd


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

SAMPLE_RATE = 16_000        # Hz — Whisper expects 16kHz
CHANNELS = 1                # mono
SILENCE_THRESHOLD = 0.01    # RMS amplitude below this = silence
SILENCE_DURATION = 1.5      # seconds of silence before we stop recording
CHUNK_DURATION = 0.1        # seconds per audio chunk while recording
MAX_RECORD_SECONDS = 30     # hard cap to prevent runaway recordings


# ---------------------------------------------------------------------------
# Lazy model loader
# ---------------------------------------------------------------------------

_whisper_model = None


def _get_model():
    """Load the faster-whisper model once and cache it."""
    global _whisper_model
    if _whisper_model is None:
        try:
            from faster_whisper import WhisperModel
        except ImportError:
            raise RuntimeError(
                "faster-whisper is not installed.\n"
                "Run:  pip install faster-whisper"
            )
        print("Loading Whisper model (first use — this takes a moment)...")
        # "base" is the right balance of speed and accuracy for short git commands.
        # cpu + int8 keeps it fast on machines without a GPU.
        _whisper_model = WhisperModel("base", device="cpu", compute_type="int8")
        print("Whisper model ready.\n")
    return _whisper_model


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def record_and_transcribe() -> str:
    """
    Record from the default microphone until silence is detected, then
    return the transcribed text. Raises RuntimeError on failure.
    """
    print("Listening... (speak now, recording stops after silence)")
    audio_data = _record_until_silence()

    if audio_data is None or len(audio_data) == 0:
        raise RuntimeError("No audio captured.")

    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        tmp_path = Path(tmp.name)

    _save_wav(audio_data, tmp_path)

    try:
        text = _transcribe(tmp_path)
    finally:
        tmp_path.unlink(missing_ok=True)

    return text.strip()


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _record_until_silence() -> np.ndarray | None:
    """
    Record audio in chunks. Stop when SILENCE_DURATION seconds of
    consecutive silence is detected, or MAX_RECORD_SECONDS is reached.
    Returns a 1-D float32 numpy array.
    """
    chunk_size = int(SAMPLE_RATE * CHUNK_DURATION)
    max_chunks = int(MAX_RECORD_SECONDS / CHUNK_DURATION)

    all_chunks: list[np.ndarray] = []
    silent_chunks = 0
    silent_chunks_needed = int(SILENCE_DURATION / CHUNK_DURATION)
    recording_started = False  # don't stop before the user has spoken

    try:
        with sd.InputStream(samplerate=SAMPLE_RATE, channels=CHANNELS, dtype="float32") as stream:
            for _ in range(max_chunks):
                chunk, _ = stream.read(chunk_size)
                flat = chunk.flatten()
                all_chunks.append(flat)

                rms = float(np.sqrt(np.mean(flat ** 2)))

                if rms > SILENCE_THRESHOLD:
                    recording_started = True
                    silent_chunks = 0
                elif recording_started:
                    silent_chunks += 1
                    if silent_chunks >= silent_chunks_needed:
                        break  # enough silence — user has finished speaking
    except Exception as exc:
        raise RuntimeError(f"Microphone error: {exc}") from exc

    if not all_chunks:
        return None

    return np.concatenate(all_chunks)


def _save_wav(audio: np.ndarray, path: Path) -> None:
    """Write a float32 numpy array to a 16-bit PCM WAV file."""
    pcm = (audio * 32767).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(CHANNELS)
        wf.setsampwidth(2)          # 16-bit = 2 bytes
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(pcm.tobytes())


def _transcribe(path: Path) -> str:
    """Run faster-whisper on the WAV file and return the transcript."""
    model = _get_model()
    segments, _ = model.transcribe(str(path), language="en")
    return " ".join(seg.text for seg in segments)
