"""Synthetic engineering fixtures only; these are not medical images/evidence.

Run from backend: python -m tests.image_samples
"""
from pathlib import Path

import cv2
import numpy as np


def sample_pixels(kind="clear", size=512):
    y, x = np.indices((size, size))
    pixels = np.where((x // 16 + y // 16) % 2, 180, 70).astype(np.uint8)
    if kind == "blurred":
        return cv2.GaussianBlur(pixels, (0, 0), 12)
    if kind == "dark":
        return np.full((size, size), 8, dtype=np.uint8)
    if kind == "bright":
        return np.full((size, size), 248, dtype=np.uint8)
    if kind == "low-contrast":
        return np.where(pixels > 100, 130, 125).astype(np.uint8)
    return pixels


def image_bytes(kind="clear", size=512, extension=".png"):
    success, data = cv2.imencode(extension, sample_pixels(kind, size))
    assert success
    return data.tobytes()


if __name__ == "__main__":
    output = Path(__file__).parent / "generated"
    output.mkdir(exist_ok=True)
    for kind in ["clear", "blurred", "dark", "bright", "low-contrast"]:
        (output / f"synthetic-{kind}.png").write_bytes(image_bytes(kind))
    (output / "synthetic-small.png").write_bytes(image_bytes(size=64))
    (output / "synthetic-clear.jpg").write_bytes(image_bytes(extension=".jpg"))
    (output / "synthetic-corrupted.png").write_bytes(b"not an image")
    print(f"Synthetic non-medical fixtures: {output.resolve()}")
