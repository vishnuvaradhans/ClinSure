"""Isolated, offline CPU inference. Invoked only by LocalTransformersAdapter."""
import io
import json
import sys


def main():
    import torch
    from PIL import Image
    from transformers import AutoImageProcessor, AutoModelForImageClassification

    torch.set_num_threads(2)
    model_id, revision = sys.argv[1:3]
    options = dict(revision=revision, local_files_only=True, trust_remote_code=False)
    processor = AutoImageProcessor.from_pretrained(model_id, use_fast=False, **options)
    model = AutoModelForImageClassification.from_pretrained(model_id, weights_only=True, **options)
    model.eval()
    with Image.open(io.BytesIO(sys.stdin.buffer.read())) as image:
        inputs = processor(images=image.convert("RGB"), return_tensors="pt")
    with torch.inference_mode():
        scores = model(**inputs).logits.softmax(dim=-1)[0].tolist()
    print(json.dumps([{"label": model.config.id2label[i], "score": score}
                      for i, score in enumerate(scores)]))


if __name__ == "__main__":
    main()
