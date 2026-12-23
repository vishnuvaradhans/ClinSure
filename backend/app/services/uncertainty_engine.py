"""Engineering reliability checks, not disease probabilities or clinical certainty."""
from math import isclose

from pydantic import ValidationError

from app.config.image_model import DEFAULT_MODEL, DEFAULT_REVISION, LABELS
from app.config.safety import THRESHOLDS, SafetyThresholds
from app.models.image_model import ImageModelResult
from app.models.safety import UncertaintyMetrics, UncertaintyResult


def assess_uncertainty(model: ImageModelResult | dict | None, *, image_requested: bool,
                       thresholds: SafetyThresholds = THRESHOLDS) -> UncertaintyResult:
    if not image_requested:
        return UncertaintyResult(assessed=False, uncertain=False,
                                 domain_status="NOT_APPLICABLE", thresholds=thresholds)
    # No domain detector or verified acquisition metadata exists. Never infer
    # skin-lesion capture suitability from sharpness, class label, score or MIME type.
    reasons = ["MODEL_DOMAIN_UNCERTAIN"]
    domain = "UNVERIFIED"
    metrics = UncertaintyMetrics()

    def result():
        return UncertaintyResult(assessed=True, uncertain=bool(reasons), domain_status=domain,
                                 reason_codes=list(dict.fromkeys(reasons)), metrics=metrics,
                                 thresholds=thresholds)

    if model is None:
        reasons.append("MODEL_OUTPUT_MISSING")
        return result()
    try:
        # Revalidate even constructed instances at this independent safety boundary.
        model = ImageModelResult.model_validate(model.model_dump() if isinstance(model, ImageModelResult) else model)
    except (ValidationError, TypeError, ValueError):
        reasons.append("MODEL_OUTPUT_INCOMPLETE")
        return result()
    if model.is_mock or model.mode == "mock":
        reasons.append("MODEL_MOCK")
    if not model.is_mock and (model.model_name != DEFAULT_MODEL or model.model_revision != DEFAULT_REVISION):
        reasons.append("MODEL_CONFIGURATION_UNVERIFIED")
    if not model.inference_success:
        reasons.append(model.error or "MODEL_ERROR")
        # Unsupported encoding/input from an adapter does not prove anatomical
        # domain mismatch. Keep domain UNVERIFIED; preserve the distinct error.
        if model.error == "MODEL_RESPONSE_INVALID":
            reasons.append("MODEL_OUTPUT_INCOMPLETE")
        return result()
    predictions = sorted(model.predictions, key=lambda p: p.score, reverse=True)
    if not predictions:
        reasons.append("MODEL_OUTPUT_INCOMPLETE")
        return result()
    top = predictions[0]
    second = predictions[1].score if len(predictions) > 1 else None
    margin = top.score - second if second is not None else None
    total = sum(p.score for p in predictions)
    metrics = UncertaintyMetrics(top_score=top.score, second_score=second,
        top_score_margin=margin, score_sum=total, prediction_count=len(predictions))
    labels = [p.label for p in predictions]
    expected = {"DEMO_PATTERN_A", "DEMO_PATTERN_B"} if model.is_mock else set(LABELS)
    complete = (
        len(labels) == len(expected) and set(labels) == expected
        and isclose(total, 1.0, rel_tol=0, abs_tol=thresholds.score_sum_tolerance)
        and model.confidence == top.score and model.top_prediction == top.label
        and model.error is None and model.mode in {"local", "huggingface", "mock"}
        and model.is_mock == (model.mode == "mock")
    )
    if not complete:
        reasons.append("MODEL_OUTPUT_INCOMPLETE")
    # Compare unrounded values. isclose handles only floating-point boundary noise.
    if top.score < thresholds.model_confidence and not isclose(top.score, thresholds.model_confidence, abs_tol=1e-12, rel_tol=0):
        reasons.append("LOW_MODEL_CONFIDENCE")
    if margin is not None and margin < thresholds.top_score_margin and not isclose(margin, thresholds.top_score_margin, abs_tol=1e-12, rel_tol=0):
        reasons.append("SMALL_TOP_SCORE_MARGIN")
    return result()
