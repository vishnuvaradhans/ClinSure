from datetime import datetime, timezone
from uuid import uuid4

from app.models.screening import SkinRequest, ReferralLevel, ScreeningRequest, ScreeningResult, ScreeningStatus
from app.services.triage_engine import triage
from app.services.image_quality import analyze_image
from app.services.image_model import analyze_image as analyze_model
from app.services.uncertainty_engine import assess_uncertainty
from app.services.contradiction_detector import assess_compatibility
from app.services.referral_engine import decide_referral


def receive_screening(request: ScreeningRequest | SkinRequest, image: bytes | None = None, content_type: str | None = None, on_progress=None) -> ScreeningResult:
    """Quality gate, structured signals, deterministic safety decision, result envelope."""
    if image is not None and on_progress:
        on_progress("quality_checking")
    quality = analyze_image(image, content_type or "") if image is not None else None
    rejected = quality is not None and not quality.usable
    urgent = rejected and isinstance(request, SkinRequest) and triage(request).referral_level == ReferralLevel.PRIORITY_REVIEW
    if rejected and not urgent:
        # Terminal quality gate. Never send rejected images to any model adapter.
        return ScreeningResult(
            case_id=uuid4(), status=ScreeningStatus.IMAGE_RETAKE_REQUIRED,
            reason_codes=[issue.value for issue in quality.issues],
            message="The uploaded image did not pass the image quality check. Please upload a clearer image. Image quality does not assess symptom urgency; you can remove the image to submit the questionnaire alone.",
            image_quality=quality, created_at=datetime.now(timezone.utc),
        )
    model = None
    if quality is not None and quality.usable:
        if on_progress:
            on_progress("quality_passed")
        model = analyze_model(image, content_type or "", on_start=on_progress)
    questionnaire = triage(request)
    uncertainty = assess_uncertainty(model, image_requested=quality is not None)
    contradiction = assess_compatibility(questionnaire, model, uncertainty, image_requested=quality is not None)
    decision = decide_referral(questionnaire, quality, model, uncertainty, contradiction, urgent_retake=urgent)
    return ScreeningResult(
        case_id=uuid4(),
        status=ScreeningStatus.COMPLETED,
        referral_level=decision.referral_level,
        human_review_required=decision.human_review_required,
        reason_codes=list(decision.reason_codes),
        message=decision.message,
        image_quality=quality,
        model_outputs=model,
        model_confidence=model.confidence if model else None,
        uncertainty=uncertainty,
        contradiction=contradiction,
        safety=decision.safety,
        created_at=datetime.now(timezone.utc),
    )
