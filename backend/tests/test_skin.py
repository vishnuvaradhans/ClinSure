import json
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.services.symptom_extractor import extract_skin
from tests.image_samples import image_bytes
from tests.test_voice import audio

client = TestClient(app)


def form(**changes):
    return dict(questionnaire="skin-v1", confirmed=True, symptoms=dict({
        "body_area":"face", "duration":"under_week", "changed":False,
        "bleeding_or_nonhealing":False, "inflammation":False, "fever_or_severe_pain":False
    }, **changes))


@pytest.mark.parametrize("changes,level", [
    ({}, "SELF_CARE"), ({"duration":"weeks"}, "ROUTINE_REVIEW"),
    ({"changed":True}, "CLINICAL_REVIEW"), ({"inflammation":True}, "CLINICAL_REVIEW"),
    ({"bleeding_or_nonhealing":True}, "PRIORITY_REVIEW"),
    ({"fever_or_severe_pain":True,"duration":None}, "PRIORITY_REVIEW"),
    ({"changed":None}, "HUMAN_REVIEW"),
])
def test_screening(changes, level):
    result = client.post("/api/screening", json=form(**changes)).json()
    assert result["referral_level"] == level
    assert result["human_review_required"] == (None in changes.values())
    assert result["case_id"] and result["input_metadata"]["confirmed"]


def test_validation():
    for data in [{**form(),"confirmed":False}, {**form(),"confirmed":1}, form(changed="false"), form(numbness=False)]:
        assert client.post("/api/screening", json=data).status_code == 422
    data = form()
    del data["symptoms"]["changed"]
    assert client.post("/api/screening", json=data).json()["human_review_required"]


@pytest.mark.parametrize("kind", ["dark","clear"])
def test_urgent_even_with_image(kind, monkeypatch):
    monkeypatch.setenv("ENABLE_IMAGE_MODEL","true")
    monkeypatch.setenv("MODEL_MODE","mock")
    with patch("app.services.image_model.MockAdapter.predict",return_value=[
        {"label":"DEMO_PATTERN_A","score":.99},{"label":"DEMO_PATTERN_B","score":.01}]) as model:
        result = client.post("/api/screening",data={"questionnaire":json.dumps(form(fever_or_severe_pain=True))},
                             files={"image":("spot.png", image_bytes(kind),"image/png")}).json()
    assert result["referral_level"] == "PRIORITY_REVIEW" and result["human_review_required"]
    assert model.call_count == int(kind == "clear")
    audit = client.get("/api/cases/"+result["case_id"]+"/audit").json()
    assert audit["model_status"] == ("MOCK" if kind == "clear" else "SKIPPED_QUALITY_GATE")


def test_voice(monkeypatch):
    monkeypatch.setenv("STT_MODE","mock")
    session = client.post("/api/voice/transcribe",content=audio(),headers={"Content-Type":"audio/wav"}).json()["session_id"]
    data = client.post("/api/voice/extract", json=dict(session_id=session,questionnaire="skin-v1",
        transcript="On my arm. For three days. I have fever. No bleeding.")).json()["candidate"]
    assert data["fever_or_severe_pain"] is True and data["bleeding_or_nonhealing"] is None
    assert data["body_area"] == "arms" and data["duration"] == "under_week"
    request = form(**data,note="private fictional note")
    typed = client.post("/api/screening",json=request).json()
    voice = dict(request,input_method="VOICE")
    assert client.post("/api/screening",json=voice).status_code == 409
    token = client.post("/api/voice/confirm",json=dict(session_id=session,confirmed=True,questionnaire=request)).json()
    result = client.post("/api/screening",json={**voice,**token}).json()
    assert result["input_metadata"]["confirmed"]
    assert result["reason_codes"] == typed["reason_codes"]
    assert "private fictional note" not in client.get("/api/cases/"+result["case_id"]+"/audit").text
    voice["symptoms"]["note"] = "changed"
    assert client.post("/api/screening",json={**voice,**token}).status_code == 409


@pytest.mark.parametrize("text", ["No fever.", "Maybe fever.", "Fever. No fever.", ""])
def test_unknown_group(text):
    assert extract_skin(text).fever_or_severe_pain is None
