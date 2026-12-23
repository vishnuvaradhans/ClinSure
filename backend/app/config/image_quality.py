"""Prototype engineering thresholds, NOT clinically validated measures.

All upload limits and image-quality thresholds are configured here.
"""
from dataclasses import dataclass


MAX_UPLOAD_BYTES = 5 * 1024 * 1024
MAX_QUESTIONNAIRE_BYTES = 32 * 1024
MAX_REQUEST_BYTES = MAX_UPLOAD_BYTES + 64 * 1024
ALLOWED_CONTENT_TYPES = {"image/jpeg": "JPEG", "image/png": "PNG"}
MAX_IMAGE_PIXELS = 12_000_000
MAX_IMAGE_DIMENSION = 6000


@dataclass(frozen=True)
class QualityThresholds:
    min_dimension: int = 256
    min_blur_score: float = 100.0
    min_brightness: float = 40.0
    max_brightness: float = 215.0
    min_contrast: float = 20.0
    analysis_max_dimension: int = 1024


THRESHOLDS = QualityThresholds()
