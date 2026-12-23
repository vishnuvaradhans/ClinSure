"""Explicit model-weight download; never run automatically on uploaded images."""
from huggingface_hub import snapshot_download
from app.config.image_model import ModelSettings

settings = ModelSettings.from_env()
snapshot_download(settings.model_id, revision=settings.revision,
                  allow_patterns=["config.json", "preprocessor_config.json", "pytorch_model.bin", "*.safetensors"])
print("Pretrained model cached. Local inference can now run offline.")
