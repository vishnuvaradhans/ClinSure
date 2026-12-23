"""Transport boundary reusable by future authenticated IVR adapters."""
import os
from fastapi import APIRouter, HTTPException, Request
from starlette.concurrency import run_in_threadpool
from pydantic import Field, StrictBool
from app.models.voice import VoiceModel, ExtractionRequest, Candidate
from app.models.screening import ScreeningRequest, SkinRequest
from app.services.case_store import save_voice_attempt
from app.services import speech_to_text, symptom_extractor, voice_sessions

router = APIRouter(prefix="/api/voice", tags=["Voice accessibility"])

@router.get("/config")
def config():
    return {"stt_mode": os.getenv("STT_MODE", "local"), "extraction_mode": os.getenv("SYMPTOM_EXTRACTION_MODE", "rules"),
            "tts_mode": os.getenv("TTS_MODE", "browser"), "max_seconds": 30, "max_bytes": speech_to_text.MAX_AUDIO_BYTES}

@router.post("/transcribe")
async def transcribe(request: Request, language: str = "auto"):
    if request.headers.get("content-type", "").split(";")[0] not in {"audio/wav", "audio/x-wav"}:
        raise HTTPException(415, detail="Use mono 16 kHz PCM WAV audio.")
    audio = bytearray()
    async for chunk in request.stream():
        audio.extend(chunk)
        if len(audio) > speech_to_text.MAX_AUDIO_BYTES:
            raise HTTPException(413, detail="Recording exceeds the 30-second audio limit.")
    result = await run_in_threadpool(speech_to_text.transcribe, bytes(audio), language)
    audio.clear()
    persistence = await run_in_threadpool(save_voice_attempt, result)
    return {**result.model_dump(), "attempt_persistence": persistence, "session_id": voice_sessions.create(result) if result.success else None}

@router.post("/extract")
def extract(request: ExtractionRequest):
    try:
        candidate = (symptom_extractor.extract_skin(request.transcript) if request.questionnaire
                     else Candidate.model_validate(symptom_extractor.extract(request.transcript)))
    except Exception:
        raise HTTPException(422, detail={"code": "EXTRACTION_FAILED", "message": "Could not extract symptoms. Edit the transcript, retry, or use the questionnaire."}) from None
    voice_sessions.extracted(request.session_id, request.transcript, candidate)
    incomplete = None in candidate.model_dump().values()
    return {"candidate": candidate.model_dump(), "reason_codes": ["USER_CORRECTION_REQUIRED"] + (["EXTRACTION_INCOMPLETE"] if incomplete else [])}

class Confirmation(VoiceModel):
    session_id: str = Field(min_length=20, max_length=128)
    confirmed: StrictBool
    questionnaire: SkinRequest | ScreeningRequest

@router.post("/confirm")
def confirm(request: Confirmation):
    if request.confirmed is not True or request.questionnaire.input_method != "TYPED" or request.questionnaire.voice_token is not None:
        raise HTTPException(422, detail="Explicit review of the current questionnaire is required.")
    return {"voice_token": voice_sessions.confirm(request.session_id, request.questionnaire)}
