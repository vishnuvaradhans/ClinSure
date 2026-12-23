from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, StrictBool

ModelCode = Literal[
    "MODEL_SUCCESS", "MODEL_MOCK", "MODEL_UNAVAILABLE", "MODEL_TIMEOUT",
    "MODEL_RESPONSE_INVALID", "MODEL_DISABLED", "MODEL_ERROR",
    "MODEL_CONFIGURATION_ERROR", "MODEL_TOKEN_MISSING", "MODEL_UNSUPPORTED_IMAGE",
]


class Prediction(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)
    label: str = Field(min_length=1, max_length=128)
    score: float = Field(ge=0, le=1)


class ImageModelResult(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    model_name: str
    model_revision: str
    mode: str
    is_mock: StrictBool = False
    top_prediction: str | None = None
    confidence: float | None = Field(default=None, ge=0, le=1)
    predictions: list[Prediction] = Field(default_factory=list)
    inference_success: StrictBool = False
    error: ModelCode | None = None
    reason_codes: list[ModelCode] = Field(default_factory=list)
