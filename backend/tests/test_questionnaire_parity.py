import pytest
from app.models.screening import ScreeningRequest
from app.services.symptom_extractor import extract
from app.services.triage_engine import triage
from app.services import voice_sessions
from app.models.voice import Transcription
from tests.test_triage import payload


@pytest.mark.parametrize("text", ["I have a fever.", "मुझे बुखार है।", "Mujhe bukhar hai.", "எனக்கு காய்ச்சல் இருக்கு."])
def test_confirmed_parity(text):
    candidate = extract(text)
    assert candidate.fever is True and candidate.bleeding is None
    session = voice_sessions.create(Transcription(success=True, transcript=text))
    voice_sessions.extracted(session, text, candidate)
    manual = ScreeningRequest.model_validate(payload(fever=True, body_area="arm", previous_episode=None))
    token = voice_sessions.confirm(session, manual)
    voice = ScreeningRequest.model_validate({**manual.model_dump(), "voice_token":token, "input_method":"VOICE"})
    assert voice_sessions.verify(voice).confirmed
    assert triage(manual) == triage(voice) == triage(ScreeningRequest.model_validate(payload(fever=True)))


def test_unclear_speech():
    assert extract("मुझे बुखार नहीं है।").fever is False
    assert extract("मुझे बुखार है। शायद बुखार नहीं है।").fever is None
