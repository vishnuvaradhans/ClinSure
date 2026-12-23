"""In-memory WAV STT adapter. Explicit local/mock/disabled; no fallback."""
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
import wave
import numpy as np
from app.models.voice import Transcription

MODEL = "openai/whisper-tiny"
REVISION = "169d4a4341b33bc18d8881c4b69c2e104e1cc0af"
MAX_AUDIO_BYTES = 960044
MAX_SECONDS = 30
_LOCK = threading.BoundedSemaphore(1)

def validate_audio(audio):
    if len(audio) > MAX_AUDIO_BYTES: raise ValueError("AUDIO_TOO_LARGE")
    try:
        with wave.open(io.BytesIO(audio), "rb") as wav:
            if wav.getnchannels() != 1 or wav.getsampwidth() != 2 or wav.getframerate() != 16000 or wav.getcomptype() != "NONE":
                raise ValueError("AUDIO_UNREADABLE")
            frames = wav.getnframes()
            pcm = wav.readframes(frames)
            if len(pcm) != frames * 2: raise ValueError("AUDIO_UNREADABLE")
            if frames < 8000: raise ValueError("AUDIO_TOO_SHORT")
            if frames > 480000: raise ValueError("AUDIO_TOO_LONG")
            if np.max(np.abs(np.frombuffer(pcm, dtype="<i2").astype(np.int32))) < 32:
                raise ValueError("TRANSCRIPT_UNCLEAR")
    except (wave.Error, EOFError):
        raise ValueError("AUDIO_UNREADABLE") from None

def transcribe(audio, language="auto"):
    mode = os.getenv("STT_MODE", "local")
    try:
        validate_audio(audio)
        if language not in {"auto", "en", "hi", "ta", "tanglish"}: raise ValueError("LANGUAGE_UNSUPPORTED")
        if mode == "mock":
            return Transcription(success=True, transcript="I have redness. I have swelling. For three days.", language="en", is_mock=True)
        if mode != "local": raise ValueError("STT_UNAVAILABLE")
        if not _LOCK.acquire(blocking=False): raise ValueError("STT_BUSY")
        try:
            process = subprocess.run(
                [sys.executable, str(Path(__file__).with_name("whisper_worker.py")), MODEL, REVISION, "auto" if language == "tanglish" else language],
                input=audio, capture_output=True, timeout=90,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
                env={**os.environ, "HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1", "PYTHONUTF8": "1"},
            )
            if process.returncode: raise ValueError("STT_UNAVAILABLE")
            result = Transcription.model_validate(json.loads(process.stdout))
            if not result.success or not result.transcript.strip() or result.is_mock:
                raise ValueError("TRANSCRIPT_UNCLEAR")
            return result
        finally:
            _LOCK.release()
    except subprocess.TimeoutExpired:
        return Transcription(success=False, error="STT_TIMEOUT")
    except Exception as exc:
        known = {"AUDIO_TOO_LARGE", "AUDIO_UNREADABLE", "AUDIO_TOO_SHORT", "AUDIO_TOO_LONG", "TRANSCRIPT_UNCLEAR", "LANGUAGE_UNSUPPORTED", "STT_UNAVAILABLE", "STT_BUSY"}
        code = str(exc) if isinstance(exc, ValueError) and str(exc) in known else "STT_UNAVAILABLE"
        return Transcription(success=False, error=code, is_mock=mode == "mock")
