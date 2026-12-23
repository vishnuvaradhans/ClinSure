from enum import Enum

from pydantic import BaseModel, ConfigDict, Field


class ImageIssue(str, Enum):
    TOO_BLURRY = "IMAGE_TOO_BLURRY"
    TOO_DARK = "IMAGE_TOO_DARK"
    TOO_BRIGHT = "IMAGE_TOO_BRIGHT"
    LOW_RESOLUTION = "IMAGE_LOW_RESOLUTION"
    LOW_CONTRAST = "IMAGE_LOW_CONTRAST"


class ImageQualityResult(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    usable: bool
    blur_score: float = Field(ge=0)
    blurry: bool
    brightness_score: float = Field(ge=0, le=255)
    contrast_score: float = Field(ge=0)
    width: int = Field(gt=0)
    height: int = Field(gt=0)
    issues: list[ImageIssue] = Field(default_factory=list)
