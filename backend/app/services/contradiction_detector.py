"""Conservative compatibility framework. No disease-to-symptom mappings exist."""
from app.models.image_model import ImageModelResult
from app.models.safety import ContradictionResult, UncertaintyResult
from app.services.triage_engine import TriageDecision


def assess_compatibility(questionnaire: TriageDecision, model: ImageModelResult | None,
                         uncertainty: UncertaintyResult, *, image_requested: bool) -> ContradictionResult:
    if not image_requested:
        return ContradictionResult(status="NOT_APPLICABLE")
    reasons = ["COMPARISON_UNAVAILABLE"]
    if questionnaire.human_review_required or model is None or not model.inference_success:
        reasons.append("INSUFFICIENT_COMPARISON_INFORMATION")
    if uncertainty.domain_status != "NOT_APPLICABLE":
        reasons.append("MODEL_DOMAIN_UNSUPPORTED" if uncertainty.domain_status == "UNSUPPORTED" else "MODEL_DOMAIN_UNCERTAIN")
    # Lesion categories do not encode absence of fever, bleeding, pain, etc.
    # A high score or apparently benign label is never evidence of compatibility.
    # Future reviewed rules belong here and must identify their rule IDs.
    return ContradictionResult(status="COMPARISON_UNAVAILABLE", reason_codes=reasons)
