"""Unvalidated hackathon rules only; professional review is required before real use.

Questionnaire baseline selection lives here; referral_engine owns the final decision.
No free-text interpretation, diagnosis, or AI is used by questionnaire rules.
Thresholds and signal groupings demonstrate software behavior, not clinical validity.
"""
from dataclasses import dataclass

from app.models.screening import ReferralLevel, ScreeningRequest


SIGNAL_CODES = {
    "pain": "PAIN_PRESENT",
    "worsening_pain": "WORSENING_PAIN",
    "swelling": "SWELLING_PRESENT",
    "redness": "REDNESS_PRESENT",
    "spreading_redness": "SPREADING_REDNESS",
    "fever": "FEVER_PRESENT",
    "bleeding": "BLEEDING_PRESENT",
    "discharge": "DISCHARGE_PRESENT",
    "numbness": "NUMBNESS_PRESENT",
    "recent_injury": "RECENT_INJURY",
    "worsening_over_time": "WORSENING_SYMPTOMS",
}
MESSAGES = {
    ReferralLevel.SELF_CARE: "No high-priority signal was identified by these prototype rules from the structured answers. This does not rule out a serious problem. Monitor your symptoms and seek medical help if they persist or worsen.",
    ReferralLevel.ROUTINE_REVIEW: "A routine medical review is recommended if symptoms persist or worsen.",
    ReferralLevel.CLINICAL_REVIEW: "A healthcare professional should review this case.",
    ReferralLevel.PRIORITY_REVIEW: "Prompt medical evaluation is recommended.",
    ReferralLevel.HUMAN_REVIEW: "Some questionnaire information is missing. A healthcare professional should review this case.",
}
# Demonstration constants, not clinically validated thresholds.
PERSISTENCE_DAYS = 7
CONCERNING_SIGNAL_COUNT = 2


@dataclass(frozen=True)
class TriageDecision:
    referral_level: ReferralLevel
    reason_codes: tuple[str, ...]
    message: str
    human_review_required: bool


def triage(request: ScreeningRequest) -> TriageDecision:
    symptoms = request.symptoms
    reasons = [code for field, code in SIGNAL_CODES.items() if getattr(symptoms, field) is True]
    incomplete = any(getattr(symptoms, field) is None for field in SIGNAL_CODES)
    incomplete = incomplete or (request.age is None and request.age_range is None)
    if symptoms.duration_days >= PERSISTENCE_DAYS:
        reasons.append("PERSISTENT_SYMPTOMS")
    if incomplete:
        reasons.append("INCOMPLETE_QUESTIONNAIRE")

    # Evaluate the highest priority first. Any reported bleeding is conservatively
    # escalated because this basic questionnaire does not establish severity.
    if symptoms.bleeding is True or symptoms.numbness is True:
        level = ReferralLevel.PRIORITY_REVIEW
    elif incomplete:
        level = ReferralLevel.HUMAN_REVIEW
    elif (
        symptoms.worsening_pain or symptoms.spreading_redness or symptoms.worsening_over_time
        or sum(getattr(symptoms, field) is True for field in ("swelling", "redness", "fever", "discharge")) >= CONCERNING_SIGNAL_COUNT
    ):
        level = ReferralLevel.CLINICAL_REVIEW
    elif reasons:
        level = ReferralLevel.ROUTINE_REVIEW
    else:
        level = ReferralLevel.SELF_CARE
        reasons.append("NO_RULE_TRIGGERS")

    return TriageDecision(level, tuple(reasons), MESSAGES[level], incomplete)
