from datetime import datetime
from enum import Enum
from uuid import UUID
from typing import Literal

from app.models.symptoms import SymptomFlags
from pydantic import field_validator, BaseModel, ConfigDict, Field, StrictBool
from app.models.voice import InputMetadata
from app.models.image_quality import ImageQualityResult
from app.models.image_model import ImageModelResult
from app.models.referral import ReferralLevel
from app.models.safety import ContradictionResult, SafetyMetadata, UncertaintyResult


class ContractModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)



class Symptoms(SymptomFlags, ContractModel):
    body_area: str | None = Field(None, max_length=100)
    onset: str | None = Field(None, max_length=100)
    pain_severity: Literal["mild", "moderate", "severe"] | None = None
    previous_episode: StrictBool | None = None
    prior_care: StrictBool | None = None
    additional_concerns: str | None = Field(None, max_length=500)
    follow_up_detail: str | None = Field(None, max_length=300)
    description: str = Field(min_length=1, max_length=4000)
    duration_days: int = Field(ge=0, strict=True)
    # None preserves legacy requests without silently interpreting missing answers as No.


class AgeRange(str, Enum):
    CHILD = "0-17"
    ADULT = "18-64"
    OLDER_ADULT = "65+"


class ScreeningRequest(ContractModel):
    patient_id: str = Field(min_length=1, max_length=128)
    age: int | None = Field(default=None, ge=0, le=120, strict=True)
    age_range: AgeRange | None = None
    symptoms: Symptoms
    input_method: Literal["TYPED", "VOICE"] = "TYPED"
    voice_token: str | None = Field(default=None, max_length=256)


class SkinAnswers(ContractModel):
    body_area: Literal["face", "trunk", "arms", "legs", "other"] | None = None
    duration: Literal["under_week", "weeks", "months", "over_three"] | None = None
    changed: StrictBool | None = None
    bleeding_or_nonhealing: StrictBool | None = None
    inflammation: StrictBool | None = None
    fever_or_severe_pain: StrictBool | None = None


class SkinSymptoms(SkinAnswers):
    note: str | None = Field(None, max_length=500)


class SkinRequest(ContractModel):
    questionnaire: Literal["skin-v1"]
    confirmed: StrictBool
    symptoms: SkinSymptoms

    @field_validator("confirmed")
    @classmethod
    def require_confirmation(cls, value):
        if not value:
            raise ValueError("Confirm the reviewed skin answers")
        return value

    input_method: Literal["TYPED", "VOICE"] = "TYPED"
    voice_token: str | None = Field(default=None, max_length=256)


class ScreeningStatus(str, Enum):
    RECEIVED = "received"
    COMPLETED = "completed"
    IMAGE_RETAKE_REQUIRED = "image_retake_required"


class ScreeningResult(ContractModel):
    case_id: UUID
    status: ScreeningStatus
    referral_level: ReferralLevel | None = None
    human_review_required: bool = Field(
        default=False,
        description="Required by questionnaire completeness or deterministic safety checks. Never replaces referral urgency.",
    )
    reason_codes: list[str] = Field(default_factory=list)
    message: str
    image_quality: ImageQualityResult | None = None
    # Internal image signal only; never used by questionnaire triage.
    model_confidence: float | None = Field(default=None, ge=0, le=1)
    model_outputs: ImageModelResult | None = None
    uncertainty: UncertaintyResult | None = None
    contradiction: ContradictionResult | None = None
    safety: SafetyMetadata | None = None
    created_at: datetime
    input_metadata: InputMetadata = Field(default_factory=InputMetadata)
    persistence: Literal["saved", "unavailable"] | None = None
