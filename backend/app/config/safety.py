"""Prototype ENGINEERING thresholds, never clinically validated safety cutoffs."""
from pydantic import BaseModel, ConfigDict, Field

POLICY_VERSION = "lesion-binary-v1"


class SafetyThresholds(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", strict=True, allow_inf_nan=False)
    model_confidence: float = Field(default=0.80, ge=0, le=1)
    top_score_margin: float = Field(default=0.20, ge=0, le=1)
    score_sum_tolerance: float = Field(default=0.01, ge=0, le=0.05)


# Tune centrally and restart the backend. Thresholds do not validate image domain.
THRESHOLDS = SafetyThresholds()
