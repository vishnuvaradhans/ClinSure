"""Single final-referral authority. Structured AI can add caution, never reduce urgency."""
from app.config.safety import POLICY_VERSION
from app.models.image_model import ImageModelResult
from app.models.image_quality import ImageQualityResult
from app.models.referral import ReferralLevel
from app.models.safety import ContradictionResult, ReferralDecision, SafetyMetadata, UncertaintyResult
from app.services.triage_engine import MESSAGES, TriageDecision

# HUMAN_REVIEW denotes required professional review, not a separate urgent tier.
# Existing ROUTINE/CLINICAL/PRIORITY levels are retained with an additional flag.
REFERRAL_SEVERITY = {
    ReferralLevel.SELF_CARE: 0, ReferralLevel.HUMAN_REVIEW: 1,
    ReferralLevel.ROUTINE_REVIEW: 1, ReferralLevel.CLINICAL_REVIEW: 2,
    ReferralLevel.PRIORITY_REVIEW: 3,
}
HUMAN_REVIEW_MESSAGE = "The available information is not reliable enough for automated screening alone. A healthcare professional should review this case."
ROUTINE_WITH_REVIEW_MESSAGE = "A routine medical review is recommended. The available image information also requires professional review."


def decide_referral(questionnaire: TriageDecision, quality: ImageQualityResult | None,
                    model: ImageModelResult | None, uncertainty: UncertaintyResult,
                    contradiction: ContradictionResult, *, urgent_retake=False) -> ReferralDecision:
    if quality is not None and not quality.usable and not (
        urgent_retake and questionnaire.referral_level == ReferralLevel.PRIORITY_REVIEW and model is None
    ):
        # Only confirmed urgent skin screening can complete without a usable photo.
        raise ValueError("Rejected image must return a retake before referral evaluation")
    image_requested = quality is not None
    triggers = ["INCOMPLETE_QUESTIONNAIRE"] if questionnaire.human_review_required or questionnaire.referral_level == ReferralLevel.HUMAN_REVIEW else []
    safety_codes = []
    if image_requested:
        # Guard against inconsistent upstream assessments as well as normal failures.
        if urgent_retake:
            triggers.append("IMAGE_RETAKE_REQUIRED")
        if model is None:
            triggers.append("MODEL_OUTPUT_MISSING")
        elif not model.inference_success:
            triggers.append(model.error or "MODEL_ERROR")
        if model is not None and (model.is_mock or model.mode == "mock"):
            triggers.append("MODEL_MOCK")
        if uncertainty.uncertain:
            triggers.extend(uncertainty.reason_codes or ["HIGH_MODEL_UNCERTAINTY"])
        if not uncertainty.assessed or uncertainty.domain_status == "NOT_APPLICABLE":
            triggers.append("SAFETY_ASSESSMENT_INCOMPLETE")
        else:
            triggers.append("MODEL_DOMAIN_UNSUPPORTED" if uncertainty.domain_status == "UNSUPPORTED" else "MODEL_DOMAIN_UNCERTAIN")
        if contradiction.status == "COMPARISON_UNAVAILABLE":
            triggers.extend(contradiction.reason_codes or ["COMPARISON_UNAVAILABLE"])
        elif contradiction.status in {"POSSIBLE_MISMATCH", "CONTRADICTION_DETECTED"}:
            # Reserved extension point; current detector never fabricates these states.
            triggers.append("SIGNAL_CONTRADICTION" if contradiction.rule_ids else "COMPARISON_UNAVAILABLE")
        elif contradiction.status != "NO_CONTRADICTION_DETECTED":
            triggers.append("SAFETY_ASSESSMENT_INCOMPLETE")
        safety_codes.extend(dict.fromkeys(triggers))
        safety_codes.append("AI_SIGNAL_NOT_USED")
    human_review = bool(triggers)
    level = questionnaire.referral_level
    message = MESSAGES[level]  # Fixed templates, never any text from model output.
    if human_review:
        if level == ReferralLevel.SELF_CARE:
            level = ReferralLevel.HUMAN_REVIEW
            message = MESSAGES[level]
        if image_requested:
            if level == ReferralLevel.HUMAN_REVIEW:
                message = HUMAN_REVIEW_MESSAGE
            elif level == ReferralLevel.ROUTINE_REVIEW:
                message = ROUTINE_WITH_REVIEW_MESSAGE
        safety_codes.append("HUMAN_REVIEW_REQUIRED")
    if image_requested and level == ReferralLevel.PRIORITY_REVIEW:
        safety_codes.append("QUESTIONNAIRE_PRIORITY_PRESERVED")
    preserved = REFERRAL_SEVERITY[level] >= REFERRAL_SEVERITY[questionnaire.referral_level]
    if not preserved:
        raise RuntimeError("Referral urgency invariant violated")
    safety_codes = list(dict.fromkeys(safety_codes))
    # Preserve legacy no-image reason lists; the new metadata still records review.
    reasons = list(dict.fromkeys([*questionnaire.reason_codes, *(safety_codes if image_requested else [])]))
    return ReferralDecision(referral_level=level, human_review_required=human_review,
        reason_codes=reasons, message=message,
        safety=SafetyMetadata(policy_version=POLICY_VERSION,
            questionnaire_referral_level=questionnaire.referral_level,
            questionnaire_reason_codes=list(questionnaire.reason_codes),
            questionnaire_human_review_required=questionnaire.human_review_required,
            questionnaire_urgency_preserved=preserved, image_assessment_requested=image_requested,
            ai_signal_used_as_evidence=False, human_review_triggers=list(dict.fromkeys(triggers)),
            reason_codes=safety_codes))
