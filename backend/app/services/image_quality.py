"""Image usability only. No medical meaning, classification, or confidence."""
from io import BytesIO

import cv2
import numpy as np
from PIL import Image, UnidentifiedImageError

from app.config.image_quality import (
    ALLOWED_CONTENT_TYPES, MAX_IMAGE_DIMENSION, MAX_IMAGE_PIXELS,
    MAX_UPLOAD_BYTES, THRESHOLDS, QualityThresholds,
)
from app.models.image_quality import ImageIssue, ImageQualityResult


class ImageValidationError(ValueError):
    def __init__(self, code: str, message: str, status_code: int = 422):
        super().__init__(message)
        self.code = code
        self.status_code = status_code


def decode_image(data: bytes, content_type: str) -> np.ndarray:
    if not data:
        raise ImageValidationError("IMAGE_INVALID", "The image file is empty. Choose a JPG or PNG image.")
    if len(data) > MAX_UPLOAD_BYTES:
        raise ImageValidationError("IMAGE_TOO_LARGE", "The image exceeds the 5 MiB upload limit.", 413)
    expected_format = ALLOWED_CONTENT_TYPES.get(content_type)
    if expected_format is None:
        raise ImageValidationError("IMAGE_INVALID", "Only JPEG and PNG images are supported.", 415)

    try:
        # Inspect dimensions before OpenCV allocates decoded pixels. Pillow also
        # validates the container; OpenCV alone may tolerate truncated JPEGs.
        with Image.open(BytesIO(data)) as header:
            if header.format != expected_format:
                raise ImageValidationError("IMAGE_INVALID", "The file content does not match its JPEG or PNG content type.", 415)
            width, height = header.size
            if width * height > MAX_IMAGE_PIXELS or max(width, height) > MAX_IMAGE_DIMENSION:
                raise ImageValidationError("IMAGE_TOO_LARGE", "The image dimensions exceed the supported limit. Choose a smaller image.", 413)
            if getattr(header, "n_frames", 1) != 1:
                raise ImageValidationError("IMAGE_INVALID", "Choose a single still JPEG or PNG image.")
            header.verify()
        with Image.open(BytesIO(data)) as checked:
            checked.load()
        pixels = cv2.imdecode(np.frombuffer(data, dtype=np.uint8), cv2.IMREAD_UNCHANGED)
        if pixels is None or pixels.size == 0:
            raise ValueError("OpenCV could not decode image")
    except ImageValidationError:
        raise
    except (Image.DecompressionBombError, Image.DecompressionBombWarning):
        raise ImageValidationError("IMAGE_TOO_LARGE", "The image dimensions exceed the supported limit.", 413) from None
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError, cv2.error):
        raise ImageValidationError("IMAGE_CORRUPTED", "The image could not be read. Choose another JPG or PNG image.") from None

    if pixels.dtype == np.uint16:
        pixels = (pixels / 257).astype(np.uint8)
    # Transparent pixels must not conceal detail from the quality gate.
    if pixels.ndim == 3 and pixels.shape[2] == 4:
        alpha = pixels[:, :, 3:4].astype(np.float32) / 255
        pixels = (pixels[:, :, :3] * alpha + 255 * (1 - alpha)).astype(np.uint8)
    return pixels


def analyze_image(data: bytes, content_type: str, thresholds: QualityThresholds = THRESHOLDS) -> ImageQualityResult:
    pixels = decode_image(data, content_type)
    height, width = pixels.shape[:2]
    gray = pixels if pixels.ndim == 2 else cv2.cvtColor(pixels, cv2.COLOR_BGR2GRAY)
    # Bound processing cost and use a consistent maximum scale for sharpness.
    scale = min(1.0, thresholds.analysis_max_dimension / max(width, height))
    if scale < 1:
        gray = cv2.resize(gray, (max(1, round(width * scale)), max(1, round(height * scale))), interpolation=cv2.INTER_AREA)

    blur = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    brightness = float(gray.mean())
    contrast = float(gray.std())
    issues = []
    if blur < thresholds.min_blur_score:
        issues.append(ImageIssue.TOO_BLURRY)
    if brightness < thresholds.min_brightness:
        issues.append(ImageIssue.TOO_DARK)
    if brightness > thresholds.max_brightness:
        issues.append(ImageIssue.TOO_BRIGHT)
    if min(width, height) < thresholds.min_dimension:
        issues.append(ImageIssue.LOW_RESOLUTION)
    if contrast < thresholds.min_contrast:
        issues.append(ImageIssue.LOW_CONTRAST)

    return ImageQualityResult(
        usable=not issues, blur_score=round(blur, 2), blurry=ImageIssue.TOO_BLURRY in issues,
        brightness_score=round(brightness, 2), contrast_score=round(contrast, 2),
        width=width, height=height, issues=issues,
    )
