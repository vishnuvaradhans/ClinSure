"""Server-only model configuration. Disabled unless explicitly enabled."""
import os
from dataclasses import dataclass, field

from app.services.skintag_adapter import MODEL as DEFAULT_MODEL, REVISION as DEFAULT_REVISION, CLASSES as LABELS


@dataclass(frozen=True)
class ModelSettings:
    enabled: bool = False
    mode: str = "local"
    model_id: str = DEFAULT_MODEL
    revision: str = DEFAULT_REVISION
    api_url: str = ""
    token: str = field(default="", repr=False)
    timeout: float = 150
    max_retries: int = 0

    @classmethod
    def from_env(cls):
        timeout = float(os.getenv("MODEL_TIMEOUT_SECONDS", "150"))
        retries = int(os.getenv("MODEL_MAX_RETRIES", "0"))
        if not 1 <= timeout <= 150 or not 0 <= retries <= 2:
            raise ValueError("Model limits out of range")
        return cls(
            enabled=os.getenv("ENABLE_IMAGE_MODEL", "false").lower() == "true",
            mode=os.getenv("MODEL_MODE", "local").lower(),
            model_id=os.getenv("HUGGINGFACE_MODEL_ID", DEFAULT_MODEL),
            revision=os.getenv("HUGGINGFACE_MODEL_REVISION", DEFAULT_REVISION),
            api_url=os.getenv("HUGGINGFACE_API_URL", ""),
            token=os.getenv("HUGGINGFACE_API_TOKEN", ""),
            timeout=timeout, max_retries=retries,
        )
