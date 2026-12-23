from itertools import product

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.main import app
from app.models.screening import ScreeningRequest, ReferralLevel
from app.services.triage_engine import MESSAGES, SIGNAL_CODES, triage


def payload(**symptoms):
    return {"patient_id": "fictional-002", "age_range": "18-64", "symptoms": {
        "description": "Fictional test case", "duration_days": 1,
        **dict.fromkeys(SIGNAL_CODES, False), **symptoms,
    }}


@pytest.mark.parametrize("answers,level,codes", [
    ({}, "SELF_CARE", {"NO_RULE_TRIGGERS"}),
    ({"pain": True}, "ROUTINE_REVIEW", {"PAIN_PRESENT"}),
    ({"duration_days": 6}, "SELF_CARE", {"NO_RULE_TRIGGERS"}),
    ({"duration_days": 7}, "ROUTINE_REVIEW", {"PERSISTENT_SYMPTOMS"}),
    ({"worsening_over_time": True}, "CLINICAL_REVIEW", {"WORSENING_SYMPTOMS"}),
    ({"swelling": True, "fever": True}, "CLINICAL_REVIEW", {"SWELLING_PRESENT", "FEVER_PRESENT"}),
    ({"worsening_pain": True}, "CLINICAL_REVIEW", {"WORSENING_PAIN"}),
    ({"spreading_redness": True}, "CLINICAL_REVIEW", {"SPREADING_REDNESS"}),
    ({"bleeding": True}, "PRIORITY_REVIEW", {"BLEEDING_PRESENT"}),
    ({"numbness": True, "pain": True, "duration_days": 9}, "PRIORITY_REVIEW", {"NUMBNESS_PRESENT", "PAIN_PRESENT", "PERSISTENT_SYMPTOMS"}),
    ({"fever": None}, "HUMAN_REVIEW", {"INCOMPLETE_QUESTIONNAIRE"}),
    ({"fever": None, "bleeding": True}, "PRIORITY_REVIEW", {"INCOMPLETE_QUESTIONNAIRE", "BLEEDING_PRESENT"}),
])
def test_scenarios(answers, level, codes):
    decision = triage(ScreeningRequest.model_validate(payload(**answers)))
    assert decision.referral_level == level
    assert set(decision.reason_codes) == codes
    assert decision.message == MESSAGES[ReferralLevel(level)]


def test_priority_cannot_be_downgraded_by_any_other_answers():
    fields = [field for field in SIGNAL_CODES if field != "bleeding"]
    for values in product([False, True], repeat=len(fields)):
        request = ScreeningRequest.model_validate(payload(bleeding=True, **dict(zip(fields, values))))
        assert triage(request).referral_level == "PRIORITY_REVIEW"


@pytest.mark.parametrize("field,value", [("pain", "false"), ("bleeding", 1), ("duration_days", -1), ("duration_days", 2.5)])
def test_strict_symptom_validation(field, value):
    with pytest.raises(ValidationError):
        ScreeningRequest.model_validate(payload(**{field: value}))


@pytest.mark.parametrize("field,value", [("age", -1), ("age", 121), ("age", True), ("age", "35"), ("age_range", "unknown")])
def test_demographic_validation(field, value):
    with pytest.raises(ValidationError):
        ScreeningRequest.model_validate({**payload(), field: value})


def test_age_integer_example_and_normalization():
    body = payload()
    del body["age_range"]
    body.update(age=35, patient_id="  fictional-003  ")
    request = ScreeningRequest.model_validate(body)
    assert request.patient_id == "fictional-003"
    assert triage(request).referral_level == "SELF_CARE"


def test_free_text_is_not_interpreted_or_echoed():
    decision = triage(ScreeningRequest.model_validate(payload(description="FICTIONAL_PRIVATE_TEXT")))
    assert decision.referral_level == "SELF_CARE"
    assert "FICTIONAL_PRIVATE_TEXT" not in decision.message


def test_full_questionnaire_endpoint():
    response = TestClient(app).post("/api/screening", json=payload(swelling=True, fever=True))
    assert response.status_code == 200
    result = response.json()
    assert result["status"] == "completed"
    assert result["referral_level"] == "CLINICAL_REVIEW"
    assert result["human_review_required"] is False
    assert result["reason_codes"] == ["SWELLING_PRESENT", "FEVER_PRESENT"]
    assert result["message"] == "A healthcare professional should review this case."
    assert all(result[field] is None for field in ["image_quality", "model_confidence", "model_outputs"])


def test_missing_age_cannot_yield_self_care():
    body = payload()
    del body["age_range"]
    assert triage(ScreeningRequest.model_validate(body)).referral_level == "HUMAN_REVIEW"
