from dataclasses import replace
from unittest.mock import patch

import cv2
import numpy as np
import pytest

from app.config.image_quality import THRESHOLDS
from app.services.image_quality import ImageValidationError, analyze_image
from tests.image_samples import image_bytes, sample_pixels


@pytest.mark.parametrize("extension,mime", [(".png", "image/png"), (".jpg", "image/jpeg")])
def test_clear_image_passes(extension, mime):
    quality = analyze_image(image_bytes(extension=extension), mime)
    assert quality.usable
    assert not quality.blurry
    assert quality.issues == []
    assert (quality.width, quality.height) == (512, 512)
    assert quality.blur_score >= THRESHOLDS.min_blur_score
    assert THRESHOLDS.min_brightness <= quality.brightness_score <= THRESHOLDS.max_brightness
    assert quality.contrast_score >= THRESHOLDS.min_contrast


@pytest.mark.parametrize("kind,issue", [
    ("blurred", "IMAGE_TOO_BLURRY"), ("dark", "IMAGE_TOO_DARK"),
    ("bright", "IMAGE_TOO_BRIGHT"), ("low-contrast", "IMAGE_LOW_CONTRAST"),
])
def test_quality_failures(kind, issue):
    quality = analyze_image(image_bytes(kind), "image/png")
    assert not quality.usable
    assert issue in quality.issues


@pytest.mark.parametrize("size,expected", [(64, True), (255, True), (256, False)])
def test_resolution_boundary(size, expected):
    quality = analyze_image(image_bytes(size=size), "image/png")
    assert ("IMAGE_LOW_RESOLUTION" in quality.issues) is expected


@pytest.mark.parametrize("data", [b"", b"not-an-image", b"\x89PNG\r\n\x1a\ncorrupted", image_bytes()[:-20], image_bytes(extension=".jpg")[:-100]], ids=["empty", "text", "bad-png", "truncated-png", "truncated-jpeg"])
def test_invalid_or_corrupted_bytes_are_rejected(data):
    with pytest.raises(ImageValidationError) as exc:
        analyze_image(data, "image/png" if not data.startswith(b"\xff\xd8") else "image/jpeg")
    assert exc.value.code in {"IMAGE_INVALID", "IMAGE_CORRUPTED"}


def test_forged_content_type_is_rejected():
    with pytest.raises(ImageValidationError, match="does not match"):
        analyze_image(image_bytes(), "image/jpeg")


def test_pixel_limit_is_checked_before_opencv_decode(monkeypatch):
    monkeypatch.setattr("app.services.image_quality.MAX_IMAGE_PIXELS", 100)
    with patch("app.services.image_quality.cv2.imdecode") as decode:
        with pytest.raises(ImageValidationError) as exc:
            analyze_image(image_bytes(), "image/png")
        assert exc.value.code == "IMAGE_TOO_LARGE"
        decode.assert_not_called()


def test_transparent_detail_cannot_pass_as_visible_detail():
    gray = sample_pixels()
    bgra = np.dstack([gray, gray, gray, np.zeros_like(gray)])
    _, encoded = cv2.imencode(".png", bgra)
    quality = analyze_image(encoded.tobytes(), "image/png")
    assert not quality.usable
    assert "IMAGE_TOO_BRIGHT" in quality.issues
    assert "IMAGE_LOW_CONTRAST" in quality.issues


def test_thresholds_are_configurable():
    strict = replace(THRESHOLDS, min_blur_score=1_000_000)
    assert "IMAGE_TOO_BLURRY" in analyze_image(image_bytes(), "image/png", strict).issues
