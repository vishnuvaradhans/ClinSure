from pydantic import BaseModel, ConfigDict, StrictBool


class SymptomFlags(BaseModel):
    model_config = ConfigDict(extra="forbid")
    pain: StrictBool | None = None
    worsening_pain: StrictBool | None = None
    swelling: StrictBool | None = None
    redness: StrictBool | None = None
    spreading_redness: StrictBool | None = None
    fever: StrictBool | None = None
    bleeding: StrictBool | None = None
    discharge: StrictBool | None = None
    numbness: StrictBool | None = None
    recent_injury: StrictBool | None = None
    worsening_over_time: StrictBool | None = None
