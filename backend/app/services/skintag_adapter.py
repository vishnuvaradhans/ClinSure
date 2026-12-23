"""SkinTag v1. Keep raw logits inside the isolated worker."""
import json
import os
from pathlib import Path

MODEL = "skintaglabs/siglip-skin-lesion-classifier"
REVISION = "c0b8cb4bc35f4f353c3c231f4b25b8af86590912"
BASE = "google/siglip-so400m-patch14-384"
BASE_REV = "9fdffc58afc957d1a03a25b10dba0329ab15c2a3"
CLASSES = ("Benign", "Malignant")


def files(model=MODEL, revision=REVISION, offline=True):
    from huggingface_hub import snapshot_download
    options = dict(cache_dir=os.getenv("MODEL_CACHE_DIR") or None, local_files_only=offline)
    base = snapshot_download(BASE, revision=BASE_REV,
        allow_patterns=["config.json", "preprocessor_config.json"], **options)
    root = snapshot_download(model, revision=revision,
        allow_patterns=["config.json", "model_state.pt"], **options)
    cfg = json.loads((Path(root) / "config.json").read_text())
    if (cfg["model_name"], cfg["hidden_dim"], cfg["n_classes"], cfg["dropout"]) != (BASE, 256, 2, 0.3):
        raise ValueError("Unexpected SkinTag architecture")
    return base, Path(root) / "model_state.pt"


def choose_device(torch):
    requested = os.getenv("MODEL_DEVICE", "auto").lower()
    available = {"cuda": torch.cuda.is_available(), "mps": torch.backends.mps.is_available(), "cpu": True}
    if requested == "auto":
        return next(name for name, ok in available.items() if ok)
    if not available.get(requested):
        raise ValueError("Requested device unavailable")
    return requested


def scores(logits):
    import torch
    if logits.shape != (1, 2) or not torch.isfinite(logits).all():
        raise ValueError("Invalid classification logits")
    values = logits.float().softmax(dim=1)[0].tolist()
    return [dict(label=name, score=value) for name, value in zip(CLASSES, values)]


def predict(image, model=MODEL, revision=REVISION):
    import torch
    from torch import nn
    from transformers import AutoImageProcessor, SiglipConfig, SiglipModel
    torch.set_num_threads(2)
    device = choose_device(torch)
    base, checkpoint = files(model, revision)
    processor = AutoImageProcessor.from_pretrained(base, local_files_only=True, use_fast=False)
    cfg = SiglipConfig.from_pretrained(base, local_files_only=True)
    # The checkpoint includes the backbone. Avoid allocating a second set of weights.
    with torch.device("meta"):
        net = nn.Module()
        net.backbone = SiglipModel(cfg)
        net.head = nn.Module()
        net.head.net = nn.Sequential(nn.Linear(cfg.vision_config.hidden_size, 256),
            nn.BatchNorm1d(256), nn.ReLU(), nn.Dropout(0.3), nn.Linear(256, 2))
    state = torch.load(checkpoint, weights_only=True, mmap=True, map_location="cpu")
    net.load_state_dict(state, strict=True, assign=True)
    # Non-persistent position IDs are not part of the exported state.
    for module in net.modules():
        for name, buf in module.named_buffers(recurse=False):
            if buf.is_meta:
                if name != "position_ids":
                    raise ValueError("Unexpected missing buffer")
                setattr(module, name, torch.arange(buf.numel(), dtype=buf.dtype).reshape(buf.shape))
    net.eval().to(device)
    pixels = processor(images=image.convert("RGB"), return_tensors="pt").pixel_values
    if pixels.shape != (1, 3, 384, 384) or not torch.isfinite(pixels).all():
        raise ValueError("Invalid processor output")
    with torch.inference_mode():
        features = net.backbone.get_image_features(pixel_values=pixels.to(device))
        return scores(net.head.net(features if isinstance(features, torch.Tensor) else features.pooler_output))
