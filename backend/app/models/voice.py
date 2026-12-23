"""Voice transport contracts; no medical decisions."""
from typing import Literal
from app.models.symptoms import SymptomFlags
from pydantic import BaseModel, ConfigDict, Field, StrictBool, model_validator

class VoiceModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

class InputMetadata(VoiceModel):
    input_method: Literal["TYPED", "VOICE"] = "TYPED"
    stt_status: Literal["NOT_REQUESTED", "SUCCESS"] = "NOT_REQUESTED"
    language: str | None = Field(default=None, max_length=16)
    extraction_status: Literal["NOT_REQUESTED", "SUCCESS", "INCOMPLETE"] = "NOT_REQUESTED"
    confirmed: StrictBool = False
    transcript_edited: StrictBool = False
    symptoms_corrected: StrictBool = False
    is_mock: StrictBool = False


class Candidate(SymptomFlags, VoiceModel):
    duration_days: int | None = Field(..., ge=0, le=36500, strict=True)

class Transcription(VoiceModel):
    success: StrictBool
    transcript: str = Field(default="", max_length=4000)
    language: str | None = Field(default=None, max_length=16)
    error: str | None = None
    is_mock: StrictBool = False

    @model_validator(mode="after")
    def consistent_status(self):
        if self.success and (not self.transcript or self.error is not None):
            raise ValueError("Successful STT requires text and no error")
        if not self.success and (self.transcript or not self.error):
            raise ValueError("Failed STT must not provide a transcript")
        return self

class ExtractionRequest(VoiceModel):
    questionnaire: Literal["skin-v1"] | None = None
    session_id: str = Field(min_length=20, max_length=128)
    transcript: str = Field(min_length=1, max_length=4000)
