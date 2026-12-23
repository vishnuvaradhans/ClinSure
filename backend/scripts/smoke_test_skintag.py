from PIL import Image
from app.services.skintag_adapter import predict, choose_device
import torch

if __name__ == "__main__":
    image = Image.new("RGB", (400, 400), (120, 150, 170))
    result = predict(image)
    assert len(result) == 2 and abs(sum(p["score"] for p in result) - 1) < 1e-6
    print(choose_device(torch), "Synthetic inference:", result)
