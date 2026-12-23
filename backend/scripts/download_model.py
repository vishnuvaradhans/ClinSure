"""Cache only SkinTag v1 and the processor/config, then verify the pinned weights."""
import hashlib
from app.services.skintag_adapter import files, MODEL, REVISION
from app.config.image_model import ModelSettings

settings = ModelSettings.from_env()
_, checkpoint = files(settings.model_id, settings.revision, offline=False)
if (settings.model_id, settings.revision) == (MODEL, REVISION):
    with checkpoint.open("rb") as source:
        digest = hashlib.file_digest(source, "sha256").hexdigest()
    if digest != "967c888d030fde29935d814f144ff9aece7a3411359b9bb4039ef8f68fd2ec20":
        raise ValueError("SkinTag checkpoint checksum mismatch")
print("Cached", checkpoint)
