"""Server-only model configuration. Disabled unless explicitly enabled."""
import os
from dataclasses import dataclass, field

DEFAULT_MODEL = "gianlab/swin-tiny-patch4-window7-224-finetuned-skin-cancer"
DEFAULT_REVISION = "3b408dc64c66e7a39c86b87d2283146821a8be28"
LABELS = (
    "Actinic-keratoses", "Basal-cell-carcinoma", "Benign-keratosis-like-lesions",
    "Dermatofibroma", "Melanocytic-nevi", "Melanoma", "Vascular-lesions",
)


@dataclass(frozen=True)
class ModelSettings:
    enabled: bool = False
    mode: str = "local"
    model_id: str = DEFAULT_MODEL
    revision: str = DEFAULT_REVISION
    api_url: str = ""
    token: str = field(default="", repr=False)
    timeout: float = 45
    max_retries: int = 0

    @classmethod
    def from_env(cls):
        timeout = float(os.getenv("MODEL_TIMEOUT_SECONDS", "45"))
        retries = int(os.getenv("MODEL_MAX_RETRIES", "0"))
        if not 1 <= timeout <= 60 or not 0 <= retries <= 2:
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
