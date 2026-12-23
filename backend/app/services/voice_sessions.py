"""Bounded, expiring confirmation proofs. No audio or transcript retention.
Single-process prototype: sessions intentionally do not survive restart or span workers.
"""
import hashlib
import json
import secrets
import threading
import time
from fastapi import HTTPException
from app.models.voice import InputMetadata

_SESSIONS = {}
_LOCK = threading.RLock()
TTL = 900

def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()

def _get(token):
    now = time.monotonic()
    for key in list(_SESSIONS):
        if _SESSIONS[key]["expires"] <= now: del _SESSIONS[key]
    if token not in _SESSIONS:
        raise HTTPException(409, detail={"code": "VOICE_SESSION_EXPIRED", "message": "Voice review expired. Please record and review again, or use the typed questionnaire."})
    return _SESSIONS[token]

def create(stt):
    with _LOCK:
        # Purge on every operation. Stored values are hashes and bounded metadata only.
        try: _get("")
        except HTTPException: pass
        if len(_SESSIONS) >= 128:
            raise HTTPException(503, detail={"code": "VOICE_BUSY"})
        token = secrets.token_urlsafe(32)
        _SESSIONS[token] = {"expires": time.monotonic()+TTL, "transcript_hash": digest(stt.transcript),
            "metadata": InputMetadata(input_method="VOICE", stt_status="SUCCESS", language=stt.language, is_mock=stt.is_mock)}
        return token

def extracted(token, transcript, candidate):
    with _LOCK:
        session = _get(token)
        session.pop("proof", None)
        session["candidate"] = candidate.model_dump()
        session["metadata"] = session["metadata"].model_copy(update={
            "transcript_edited": digest(transcript) != session["transcript_hash"],
            "extraction_status": "INCOMPLETE" if None in candidate.model_dump().values() else "SUCCESS", "confirmed": False})

def confirm(token, questionnaire):
    with _LOCK:
        session = _get(token)
        if "candidate" not in session: raise HTTPException(409, detail={"code": "VOICE_REVIEW_REQUIRED"})
        values = questionnaire.symptoms.model_dump()
        if not session["candidate"].keys() <= values.keys():
            raise HTTPException(409, detail={"code": "VOICE_REVIEW_REQUIRED"})
        session["metadata"] = session["metadata"].model_copy(update={"confirmed": True,
            "symptoms_corrected": any(values[k] != v for k,v in session["candidate"].items())})
        proof = secrets.token_urlsafe(32)
        session["proof"] = proof
        session["questionnaire_hash"] = digest(questionnaire.model_dump(mode="json", exclude={"input_method", "voice_token"}))
        return token + "." + proof

def verify(request):
    if request.input_method == "TYPED":
        if request.voice_token is not None: raise HTTPException(422, detail="Unexpected voice confirmation token.")
        return InputMetadata(confirmed=getattr(request, "confirmed", False))
    with _LOCK:
        token, _, proof = (request.voice_token or "").partition(".")
        session = _get(token)
        expected = digest(request.model_dump(mode="json", exclude={"input_method", "voice_token"}))
        if not proof or not secrets.compare_digest(proof, session.get("proof", "")) or expected != session.get("questionnaire_hash"):
            raise HTTPException(409, detail={"code": "VOICE_REVIEW_REQUIRED", "message": "Confirm the current answers before screening."})
        return session["metadata"].model_copy(deep=True)
