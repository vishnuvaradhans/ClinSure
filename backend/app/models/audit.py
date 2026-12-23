"""Demo persistence contracts; no patient identifiers or raw questionnaire content."""
from datetime import datetime
from enum import Enum
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StrictBool
from app.models.screening import ScreeningResult, ScreeningStatus
from app.models.referral import ReferralLevel


class AuditModel(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class FollowUpStatus(str, Enum):
    PENDING_REVIEW = "PENDING_REVIEW"
    REVIEWED = "REVIEWED"
    REFERRED = "REFERRED"
    FOLLOW_UP_REQUIRED = "FOLLOW_UP_REQUIRED"
    CLOSED = "CLOSED"


class FollowUpUpdate(AuditModel):
    follow_up_status: FollowUpStatus
    note: str = Field(max_length=500)
    revision: int = Field(ge=1, strict=True)


class FollowUpRecord(FollowUpUpdate):
    case_id: UUID
    updated_at: datetime


class CaseRecord(AuditModel):
    case_id: UUID
    created_at: datetime
    referral_level: ReferralLevel | None
    human_review_required: StrictBool
    status: ScreeningStatus
    is_seeded: StrictBool
    data_label: Literal["DEMO / FICTIONAL DATA"] = "DEMO / FICTIONAL DATA"
    scenario: str
    follow_up: FollowUpRecord


class TimelineStep(AuditModel):
    stage: str
    status: str
    reason_codes: list[str]


class AuditReason(AuditModel):
    source: str
    code: str
    description: str


class AuditRecord(AuditModel):
    schema_version: Literal[1] = 1
    case_id: UUID
    timestamp: datetime
    questionnaire_referral: ReferralLevel | None
    image_quality_status: str
    model_status: str
    model_confidence: float | None
    uncertainty_status: str
    contradiction_status: str
    final_referral: ReferralLevel | None
    human_review_required: StrictBool
    reason_codes: list[str]
    reasons: list[AuditReason]
    timeline: list[TimelineStep]
    result: ScreeningResult
