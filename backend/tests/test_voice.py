import io
import json
import math
import struct
import wave
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.models.voice import Candidate, Transcription
from app.services import speech_to_text, symptom_extractor, voice_sessions, case_store
from tests.test_triage import payload
from tests.image_samples import image_bytes
from tests.test_safety import model_with_scores

client = TestClient(app)

def audio(seconds=1, silent=False):
    out=io.BytesIO()
    with wave.open(out,"wb") as wav:
        wav.setnchannels(1);wav.setsampwidth(2);wav.setframerate(16000)
        wav.writeframes(b"".join(struct.pack("<h",0 if silent else int(6000*math.sin(i*.1))) for i in range(int(16000*seconds))))
    return out.getvalue()

@pytest.fixture(autouse=True)
def isolated_voice(monkeypatch):
    monkeypatch.setenv("STT_MODE","mock")
    monkeypatch.setenv("SYMPTOM_EXTRACTION_MODE","rules")
    monkeypatch.setenv("TTS_MODE","browser")
    voice_sessions._SESSIONS.clear()
    yield
    voice_sessions._SESSIONS.clear()

def session():
    response=client.post("/api/voice/transcribe",content=audio(),headers={"Content-Type":"audio/wav"})
    assert response.status_code==200
    body=response.json()
    assert body["success"] and body["is_mock"] and body["transcript"]
    return body

def reviewed(data=None, transcript="I have redness. No fever. For three days."):
    stt=session()
    extraction=client.post("/api/voice/extract",json={"session_id":stt["session_id"],"transcript":transcript})
    assert extraction.status_code==200
    data=data or payload()
    confirmation=client.post("/api/voice/confirm",json={"session_id":stt["session_id"],"confirmed":True,"questionnaire":data})
    assert confirmation.status_code==200
    return {**data,"input_method":"VOICE","voice_token":confirmation.json()["voice_token"]}

def test_valid_audio_returns_explicit_mock_transcript():
    result=session()
    assert result["attempt_persistence"]=="saved"
    with case_store.connection() as db:
        assert db.execute("select stt_status from voice_attempts").fetchone()[0]=="SUCCESS"

@pytest.mark.parametrize("content,code",[(b"not audio","AUDIO_UNREADABLE"),(audio(.1),"AUDIO_TOO_SHORT"),(audio(1,True),"TRANSCRIPT_UNCLEAR")], ids=["unreadable","too-short","silent"])
def test_audio_failure_has_no_session_extraction_or_referral(content,code):
    with patch("app.services.symptom_extractor.extract") as extract, patch("app.services.screening.triage") as triage:
        result=client.post("/api/voice/transcribe",content=content,headers={"Content-Type":"audio/wav"}).json()
    assert result["success"] is False and result["error"]==code and result["session_id"] is None
    extract.assert_not_called();triage.assert_not_called()
    with case_store.connection() as db:
        assert db.execute("select count(*) from screening_cases").fetchone()[0]==0
        assert db.execute("select stt_status from voice_attempts").fetchone()[0]=="FAILED"

def test_real_adapter_accepts_valid_worker_contract(monkeypatch):
    monkeypatch.setenv("STT_MODE","local")
    output=Transcription(success=True,transcript="I have fever.",language="en").model_dump_json().encode()
    with patch("app.services.speech_to_text.subprocess.run") as worker:
        worker.return_value.returncode=0;worker.return_value.stdout=output
        result=speech_to_text.transcribe(audio())
    assert result.success and not result.is_mock and result.language=="en"
    assert worker.call_args.kwargs["input"]==audio()
    assert worker.call_args.kwargs["timeout"]==90

@pytest.mark.parametrize("failure",["exit","timeout","malformed"])
def test_real_stt_failure_never_falls_back_to_mock(monkeypatch,failure):
    import subprocess
    monkeypatch.setenv("STT_MODE","local")
    with patch("app.services.speech_to_text.subprocess.run") as worker:
        worker.return_value.returncode=1 if failure=="exit" else 0
        worker.return_value.stdout=b'{"success":true,"transcript":42}'
        if failure=="timeout":worker.side_effect=subprocess.TimeoutExpired("worker",90)
        result=speech_to_text.transcribe(audio())
    assert not result.success and not result.transcript and not result.is_mock

def test_candidate_unknown_negation_and_english():
    candidate=symptom_extractor.extract("I have redness. I have swelling. I do not have fever. For three days.")
    assert candidate.redness is True and candidate.swelling is True and candidate.fever is False
    assert candidate.duration_days==3 and candidate.bleeding is None

def test_romanized_hinglish_text_fixture_only():
    c=symptom_extractor.extract("Bukhar nahi hai. Sujan hai. Dard hai.")
    assert c.fever is False and c.swelling is True and c.pain is True and c.bleeding is None

@pytest.mark.parametrize("text",["Maybe fever", "Do I have fever?", "My sister has fever", "I had fever last year", "I have no fever and chills", "No fever. I have fever."])
def test_ambiguous_or_conflicting_mentions_unknown(text):
    c=symptom_extractor.extract(text)
    assert c.fever is None

@pytest.mark.parametrize("text",["Not for three days", "Maybe for three days", "For three days or four days", "For three days. For four days."])
def test_uncertain_duration_not_guessed(text):
    assert symptom_extractor.extract(text).duration_days is None

@pytest.mark.parametrize("invalid",[{}, {"fever":"yes"},{"duration_days":True},{"diagnosis":"anything"},"not-json"])
def test_malformed_extraction_rejected(invalid):
    stt=session()
    with patch("app.services.symptom_extractor.extract",return_value=invalid):
        result=client.post("/api/voice/extract",json={"session_id":stt["session_id"],"transcript":"A sample"})
    assert result.status_code==422
    result=client.post("/api/voice/confirm",json={"session_id":stt["session_id"],"confirmed":True,"questionnaire":payload()})
    assert result.status_code==409

def test_unconfirmed_and_modified_answers_never_reach_pipeline():
    unconfirmed={**payload(),"input_method":"VOICE"}
    confirmed=reviewed(payload(bleeding=True))
    modified={**confirmed,"symptoms":{**confirmed["symptoms"],"bleeding":False}}
    with patch("app.services.screening.triage") as triage:
        assert client.post("/api/screening",json=unconfirmed).status_code==409
        assert client.post("/api/screening",json=modified).status_code==409
    triage.assert_not_called()

@pytest.mark.parametrize("answers",[{}, {"pain":True},{"bleeding":True},{"fever":None},{"swelling":True,"fever":True}])
def test_corrected_voice_and_typed_same_referral(answers):
    data=payload(**answers)
    typed=client.post("/api/screening",json=data).json()
    voice=client.post("/api/screening",json=reviewed(data)).json()
    for key in ["referral_level","message","reason_codes","human_review_required","safety","uncertainty","contradiction"]:
        assert voice[key]==typed[key]
    assert voice["input_metadata"]["symptoms_corrected"]
    assert voice["input_metadata"]["confirmed"]
    audit=client.get(f"/api/cases/{voice['case_id']}/audit").json()
    assert audit["result"]["input_metadata"]["input_method"]=="VOICE"
    assert audit["result"]["input_metadata"]["transcript_edited"]
    assert audit["timeline"][0]["stage"]=="Speech transcription"

@pytest.mark.parametrize("kind,answers,expected",[("dark",{},"image_retake_required"),("clear",{},"HUMAN_REVIEW"),("clear",{"bleeding":True},"PRIORITY_REVIEW")])
def test_voice_image_quality_and_safety_unchanged(kind,answers,expected):
    data=reviewed(payload(**answers))
    with patch("app.services.screening.analyze_model",return_value=model_with_scores()) as model:
        response=client.post("/api/screening",data={"questionnaire":json.dumps(data)},files={"image":("demo.png",image_bytes(kind),"image/png")})
    assert response.status_code==200
    result=response.json()
    if kind=="dark":
        assert result["status"]==expected and result["model_outputs"] is None
        model.assert_not_called()
    else:
        assert result["referral_level"]==expected and result["human_review_required"]
        assert result["safety"]["questionnaire_urgency_preserved"]

def test_raw_audio_transcript_tokens_not_saved(tmp_path):
    data=reviewed()
    response=client.post("/api/screening",json=data)
    assert response.status_code==200
    content=case_store.database_path().read_bytes()
    for secret in [audio(), b"I have redness.", data["voice_token"].encode(), data["patient_id"].encode()]:
        assert secret not in content
    assert not any(p.suffix.lower() in {".wav",".mp3",".webm"} for p in tmp_path.rglob("*"))
    assert all("transcript" not in entry and "audio" not in entry for entry in voice_sessions._SESSIONS.values())

def test_expired_session_and_reextraction_invalidate_confirmation(monkeypatch):
    data=reviewed()
    token=data["voice_token"].split(".")[0]
    client.post("/api/voice/extract",json={"session_id":token,"transcript":"No fever."})
    assert client.post("/api/screening",json=data).status_code==409
    voice_sessions._SESSIONS[token]["expires"]=0
    assert client.post("/api/voice/confirm",json={"session_id":token,"confirmed":True,"questionnaire":payload()}).status_code==409

def test_wrong_format_and_oversize_are_rejected():
    assert client.post("/api/voice/transcribe",content=audio(),headers={"Content-Type":"image/png"}).status_code==415
    assert client.post("/api/voice/transcribe",content=b"x"*960045,headers={"Content-Type":"audio/wav"}).status_code==413

def test_disabled_providers_fail_closed(monkeypatch):
    monkeypatch.setenv("STT_MODE","disabled")
    assert not speech_to_text.transcribe(audio()).success
    monkeypatch.setenv("SYMPTOM_EXTRACTION_MODE","not-supported")
    with pytest.raises(ValueError):symptom_extractor.extract("I have fever.")


@pytest.mark.parametrize("text", ["No fever and swelling", "Maybe fever and swelling", "My sister has fever and swelling", "Bukhar nahi hai aur sujan"])
def test_compound_clause_does_not_invent_a_positive_symptom(text):
    candidate = symptom_extractor.extract(text)
    assert candidate.fever is None and candidate.swelling is None


@pytest.mark.parametrize("text", [
    "எனக்கு வீக்கம் இருக்கு. காய்ச்சல் இல்லை. மூன்று நாட்கள்.",
    "Enakku veekkam irukku. Kaichal illa. Moonu naal.",
    "I have swelling. எனக்கு காய்ச்சல் இல்லை. 3 நாட்கள்.",
])
def test_tamil_tanglish_candidates(text):
    c = symptom_extractor.extract(text)
    assert c.swelling is True and c.fever is False and c.duration_days == 3
    assert c.bleeding is None and c.pain is None


@pytest.mark.parametrize("text", [
    "காய்ச்சல் இருக்கலாம்.", "என் அம்மாவுக்கு காய்ச்சல் இருக்கு.",
    "Kaichal irukkalam.", "Enakku kaichal illa and veekkam irukku.",
    "காய்ச்சல் இருக்கு. காய்ச்சல் இல்லை.", "Kaichal irukku?",
])
def test_tamil_ambiguity_never_becomes_positive(text):
    assert symptom_extractor.extract(text).fever is None


@pytest.mark.parametrize("hint,worker_hint", [("ta", "ta"), ("tanglish", "auto")])
def test_tamil_language_hint_reaches_worker(monkeypatch, hint, worker_hint):
    monkeypatch.setenv("STT_MODE", "local")
    output = Transcription(success=True, transcript="எனக்கு வீக்கம் இருக்கு.", language="ta").model_dump_json().encode()
    with patch("app.services.speech_to_text.subprocess.run") as worker:
        worker.return_value.returncode = 0
        worker.return_value.stdout = output
        result = client.post("/api/voice/transcribe?language="+hint,content=audio(),headers={"Content-Type":"audio/wav"}).json()
    assert result["success"] and result["language"] == "ta" and not result["is_mock"]
    assert worker.call_args.args[0][-1] == worker_hint
    extracted = client.post("/api/voice/extract",json={"session_id":result["session_id"],"transcript":result["transcript"]})
    assert extracted.json()["candidate"]["swelling"] is True
    data = payload(); data["input_method"] = "VOICE"
    assert client.post("/api/screening",json=data).status_code in (409,422)
