from itertools import product
from unittest.mock import patch

import pytest
from pydantic import ValidationError

from app.config.image_model import DEFAULT_MODEL, DEFAULT_REVISION, LABELS, ModelSettings
from app.config.safety import SafetyThresholds
from app.models.image_model import ImageModelResult, Prediction
from app.models.screening import ReferralLevel, ScreeningRequest
from app.models.safety import ContradictionResult
from app.services.image_model import failure
from app.services.image_quality import analyze_image
from app.services.uncertainty_engine import assess_uncertainty
from app.services.contradiction_detector import assess_compatibility
from app.services.referral_engine import decide_referral, REFERRAL_SEVERITY, HUMAN_REVIEW_MESSAGE
from app.services.screening import receive_screening
from app.services.triage_engine import triage, TriageDecision, MESSAGES
from tests.image_samples import image_bytes
from tests.test_triage import payload
from tests.test_image_api import client, upload


def model_with_scores(scores=None, top_label=LABELS[4]):
    scores = scores or [.9, .05, .01, .01, .01, .01, .01]
    labels = [top_label, *[label for label in LABELS if label != top_label]]
    pairs = sorted(zip(labels, scores), key=lambda pair: pair[1], reverse=True)
    return ImageModelResult(model_name=DEFAULT_MODEL, model_revision=DEFAULT_REVISION,
        mode="local", inference_success=True, top_prediction=pairs[0][0], confidence=pairs[0][1],
        predictions=[Prediction(label=label, score=score) for label, score in pairs],
        reason_codes=["MODEL_SUCCESS"])


def safety_decision(answers=None, model=None):
    questionnaire = triage(ScreeningRequest.model_validate(payload(**(answers or {}))))
    uncertainty = assess_uncertainty(model, image_requested=True)
    comparison = assess_compatibility(questionnaire, model, uncertainty, image_requested=True)
    return decide_referral(questionnaire, analyze_image(image_bytes(), "image/png"), model, uncertainty, comparison)


@pytest.mark.parametrize("scores,expected", [
    ([.9,.05,.01,.01,.01,.01,.01], set()),
    ([.536,.239,.1,.05,.03,.025,.02], {"LOW_MODEL_CONFIDENCE"}),
    ([.45,.44,.03,.02,.02,.02,.02], {"LOW_MODEL_CONFIDENCE", "SMALL_TOP_SCORE_MARGIN"}),
    ([.8,.1,.02,.02,.02,.02,.02], set()),
])
def test_score_and_margin_reasons(scores, expected):
    result = assess_uncertainty(model_with_scores(scores), image_requested=True)
    assert set(result.reason_codes) == {"MODEL_DOMAIN_UNCERTAIN", *expected}
    assert result.metrics.top_score == scores[0]
    assert result.metrics.second_score == scores[1]
    assert result.metrics.top_score_margin == pytest.approx(scores[0] - scores[1])
    assert result.uncertain  # Even strong scores cannot verify domain.


@pytest.mark.parametrize("top,second,small", [(.6,.4,False),(.599,.401,True)])
def test_margin_boundary_is_independent_of_top_threshold(top, second, small):
    result = assess_uncertainty(model_with_scores([top,second,0,0,0,0,0]), image_requested=True,
                               thresholds=SafetyThresholds(model_confidence=.5, top_score_margin=.2))
    assert ("SMALL_TOP_SCORE_MARGIN" in result.reason_codes) is small
    assert "LOW_MODEL_CONFIDENCE" not in result.reason_codes


@pytest.mark.parametrize("data", [None, {}, {"confidence": .9}, "not structured"])
def test_missing_or_malformed_output_is_uncertain(data):
    result = assess_uncertainty(data, image_requested=True)
    assert result.uncertain
    assert ("MODEL_OUTPUT_MISSING" if data is None else "MODEL_OUTPUT_INCOMPLETE") in result.reason_codes


@pytest.mark.parametrize("mutation", [
    {"predictions": []}, {"confidence": .5}, {"top_prediction": "other"},
    {"predictions": [{"label": LABELS[0], "score": .9}]},
    {"predictions": [{"label": LABELS[0], "score": .5}] * 2},
    {"predictions": [{"label": label, "score": .9} for label in LABELS]},
    {"predictions": [{"label": LABELS[0], "score": float("nan")}]},
    {"predictions": [{"label": LABELS[0], "score": True}]},
    {"error": "MODEL_ERROR"}, {"mode": "unknown"},
])
def test_incomplete_or_inconsistent_output(mutation):
    data = {**model_with_scores().model_dump(), **mutation}
    result = assess_uncertainty(data, image_requested=True)
    assert result.uncertain and "MODEL_OUTPUT_INCOMPLETE" in result.reason_codes


@pytest.mark.parametrize("code", ["MODEL_UNAVAILABLE", "MODEL_TIMEOUT", "MODEL_ERROR", "MODEL_DISABLED", "MODEL_TOKEN_MISSING", "MODEL_RESPONSE_INVALID", "MODEL_UNSUPPORTED_IMAGE"])
def test_failure_causes_human_review_without_reassurance(code):
    model = failure(ModelSettings(), code)
    result = safety_decision(model=model)
    assert result.referral_level == "HUMAN_REVIEW" and result.human_review_required
    assert result.message == HUMAN_REVIEW_MESSAGE
    assert code in result.reason_codes
    assert "AI_SIGNAL_NOT_USED" in result.reason_codes
    if code == "MODEL_UNSUPPORTED_IMAGE":
        assert "MODEL_DOMAIN_UNCERTAIN" in result.reason_codes
        assert "MODEL_DOMAIN_UNSUPPORTED" not in result.reason_codes


@pytest.mark.parametrize("scores", [[.99,.01,0,0,0,0,0], [.536,.239,.1,.05,.03,.025,.02]])
def test_priority_always_remains_urgent_despite_model(scores):
    result = safety_decision({"bleeding":True}, model_with_scores(scores))
    assert result.referral_level == "PRIORITY_REVIEW"
    assert result.human_review_required
    assert result.message == "Prompt medical evaluation is recommended."
    assert "QUESTIONNAIRE_PRIORITY_PRESERVED" in result.reason_codes


def test_routine_and_clinical_preserve_urgency_with_review():
    for answers, level in [({"pain":True}, "ROUTINE_REVIEW"), ({"fever":True,"swelling":True}, "CLINICAL_REVIEW")]:
        result = safety_decision(answers, model_with_scores([.45,.44,.03,.02,.02,.02,.02]))
        assert result.referral_level == level and result.human_review_required


def test_all_numerically_valid_scores_are_still_domain_unverified():
    result = safety_decision(model=model_with_scores())
    assert result.referral_level == "HUMAN_REVIEW"
    assert result.safety.ai_signal_used_as_evidence is False
    assert "MODEL_DOMAIN_UNCERTAIN" in result.reason_codes
    assert "COMPARISON_UNAVAILABLE" in result.reason_codes
    assert result == safety_decision(model=model_with_scores())


@pytest.mark.parametrize("label", LABELS)
def test_no_invented_disease_symptom_contradictions(label):
    questionnaire = triage(ScreeningRequest.model_validate(payload(bleeding=True, fever=True)))
    model = model_with_scores(top_label=label)
    uncertainty = assess_uncertainty(model, image_requested=True)
    result = assess_compatibility(questionnaire, model, uncertainty, image_requested=True)
    assert result.status == "COMPARISON_UNAVAILABLE"
    assert "SIGNAL_CONTRADICTION" not in result.reason_codes
    assert result.rule_ids == []


def test_no_image_does_not_require_a_model_and_preserves_prior_behavior():
    for answers in [{}, {"pain":True}, {"bleeding":True}, {"fever":None}]:
        request = ScreeningRequest.model_validate(payload(**answers))
        baseline = triage(request)
        with patch("app.services.screening.analyze_model") as model:
            result = receive_screening(request)
        model.assert_not_called()
        for key in ["referral_level", "message", "human_review_required"]:
            assert getattr(result,key) == getattr(baseline,key)
        assert result.reason_codes == list(baseline.reason_codes)
        assert result.uncertainty.assessed is False and not result.uncertainty.uncertain
        assert result.contradiction.status == "NOT_APPLICABLE"


def test_quality_failure_skips_entire_safety_pipeline():
    with patch("app.services.screening.analyze_model") as model, patch("app.services.screening.decide_referral") as referral:
        result = upload(image_bytes("dark"), questionnaire=payload(bleeding=True)).json()
    model.assert_not_called()
    referral.assert_not_called()
    assert result["status"] == "image_retake_required"
    assert all(result[key] is None for key in ["model_outputs", "model_confidence", "uncertainty", "contradiction", "safety"])


def test_non_downgrade_invariant_over_every_level_class_score_and_failure():
    quality = analyze_image(image_bytes(), "image/png")
    models = [None, failure(ModelSettings(),"MODEL_TIMEOUT"),
              *[model_with_scores(scores, label) for label, scores in product(LABELS,
                  [[.99,.01,0,0,0,0,0],[.536,.239,.1,.05,.03,.025,.02],[1/7]*7])]]
    for level, model in product(ReferralLevel, models):
        q = TriageDecision(level, ("TEST_QUESTIONNAIRE",), MESSAGES[level], level == ReferralLevel.HUMAN_REVIEW)
        u = assess_uncertainty(model, image_requested=True)
        c = assess_compatibility(q, model, u, image_requested=True)
        final = decide_referral(q,quality,model,u,c)
        assert REFERRAL_SEVERITY[final.referral_level] >= REFERRAL_SEVERITY[level]
        if level != ReferralLevel.SELF_CARE:
            assert final.referral_level == level
        assert final.safety.questionnaire_urgency_preserved
        assert final.human_review_required


def test_comparison_extension_requires_rule_evidence_to_claim_contradiction():
    q = triage(ScreeningRequest.model_validate(payload()))
    model = model_with_scores()
    u = assess_uncertainty(model,image_requested=True)
    quality = analyze_image(image_bytes(),"image/png")
    for rules in [[], ["SYNTHETIC_TEST_RULE_ONLY"]]:
        c = ContradictionResult(status="CONTRADICTION_DETECTED", rule_ids=rules)
        result = decide_referral(q,quality,model,u,c)
        assert result.human_review_required
        assert ("SIGNAL_CONTRADICTION" in result.reason_codes) is bool(rules)


def test_mock_can_never_be_accepted_as_medical_evidence(monkeypatch):
    monkeypatch.setenv("ENABLE_IMAGE_MODEL","true")
    monkeypatch.setenv("MODEL_MODE","mock")
    result = upload().json()
    assert result["model_outputs"]["is_mock"]
    assert result["human_review_required"] and result["referral_level"] == "HUMAN_REVIEW"
    assert "MODEL_MOCK" in result["uncertainty"]["reason_codes"]
    assert not result["safety"]["ai_signal_used_as_evidence"]


def test_additive_api_contract_and_priority_example():
    with patch("app.services.screening.analyze_model", return_value=model_with_scores([.536,.239,.1,.05,.03,.025,.02])):
        result = upload(questionnaire=payload(bleeding=True)).json()
    assert result["referral_level"] == "PRIORITY_REVIEW"
    assert result["human_review_required"]
    assert result["uncertainty"]["metrics"]["top_score_margin"] == pytest.approx(.297)
    assert result["safety"]["questionnaire_referral_level"] == "PRIORITY_REVIEW"
    assert "LOW_MODEL_CONFIDENCE" in result["reason_codes"]
    assert len(result["reason_codes"]) == len(set(result["reason_codes"]))
    assert result["model_outputs"]["top_prediction"] not in result["message"]


@pytest.mark.parametrize("values", [{"model_confidence":float("nan")},{"top_score_margin":-1},{"model_confidence":1.1},{"score_sum_tolerance":.5}])
def test_threshold_configuration_is_bounded(values):
    with pytest.raises(ValidationError):
        SafetyThresholds(**values)


@pytest.mark.parametrize("field", ["referral_level", "uncertainty", "model_outputs", "domain_status", "safety"])
def test_client_cannot_supply_safety_decisions_or_verified_domain(field):
    assert client.post("/api/screening", json={**payload(), field: "fake-override"}).status_code == 422


def test_incomplete_questionnaire_and_priority_still_preserve_both_signals():
    result = safety_decision({"bleeding": True, "fever": None}, model_with_scores())
    assert result.referral_level == "PRIORITY_REVIEW"
    assert result.message == MESSAGES[ReferralLevel.PRIORITY_REVIEW]
    assert "INCOMPLETE_QUESTIONNAIRE" in result.reason_codes
    assert result.human_review_required
