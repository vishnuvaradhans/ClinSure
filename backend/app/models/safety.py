from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.config.safety import SafetyThresholds
from app.models.referral import ReferralLevel


class SafetyModel(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class UncertaintyMetrics(SafetyModel):
    top_score: float | None = Field(default=None, ge=0, le=1)
    second_score: float | None = Field(default=None, ge=0, le=1)
    top_score_margin: float | None = Field(default=None, ge=0, le=1)
    score_sum: float | None = Field(default=None, ge=0)
    prediction_count: int = Field(default=0, ge=0)


class UncertaintyResult(SafetyModel):
    assessed: bool
    uncertain: bool
    domain_status: Literal["UNVERIFIED", "UNSUPPORTED", "NOT_APPLICABLE"]
    reason_codes: list[str] = Field(default_factory=list)
    metrics: UncertaintyMetrics = Field(default_factory=UncertaintyMetrics)
    thresholds: SafetyThresholds = Field(default_factory=SafetyThresholds)


class ContradictionResult(SafetyModel):
    status: Literal["NOT_APPLICABLE", "COMPARISON_UNAVAILABLE", "POSSIBLE_MISMATCH", "CONTRADICTION_DETECTED", "NO_CONTRADICTION_DETECTED"]
    reason_codes: list[str] = Field(default_factory=list)
    # Empty today. Future supported rules must record their reviewed rule IDs.
    rule_ids: list[str] = Field(default_factory=list)


class SafetyMetadata(SafetyModel):
    policy_version: str
    questionnaire_referral_level: ReferralLevel
    questionnaire_reason_codes: list[str]
    questionnaire_human_review_required: bool
    questionnaire_urgency_preserved: bool
    image_assessment_requested: bool
    ai_signal_used_as_evidence: bool
    human_review_triggers: list[str] = Field(default_factory=list)
    reason_codes: list[str] = Field(default_factory=list)


class ReferralDecision(SafetyModel):
    referral_level: ReferralLevel
    human_review_required: bool
    reason_codes: list[str]
    message: str
    safety: SafetyMetadata
