"""Replaceable classifier adapters. Never selects referrals or generates medical text."""
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Callable, Protocol
from urllib.parse import urlparse

import cv2
import httpx
from pydantic import ValidationError

from app.config.image_model import LABELS, ModelSettings
from app.models.image_model import ImageModelResult, Prediction
from app.services.image_quality import ImageValidationError, decode_image


class ModelFailure(Exception):
    def __init__(self, code):
        self.code = code


class ClassifierAdapter(Protocol):
    def predict(self, image: bytes) -> list[dict]: ...


class HuggingFaceAdapter:
    def __init__(self, settings: ModelSettings):
        self.settings = settings

    def predict(self, image: bytes):
        settings = self.settings
        deadline = time.monotonic() + settings.timeout
        # No redirects: credentials and images must stay on the configured endpoint.
        with httpx.Client(follow_redirects=False, trust_env=False) as client:
            for attempt in range(settings.max_retries + 1):
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise ModelFailure("MODEL_TIMEOUT")
                try:
                    with client.stream("POST", settings.api_url, content=image,
                        headers={"Authorization": f"Bearer {settings.token}",
                                 "Content-Type": "image/png", "Accept": "application/json"},
                        timeout=remaining) as response:
                        if response.status_code in (429, 502, 503, 504) and attempt < settings.max_retries:
                            continue
                        if response.status_code in (400, 415, 422):
                            raise ModelFailure("MODEL_UNSUPPORTED_IMAGE")
                        if response.status_code != 200:
                            raise ModelFailure("MODEL_UNAVAILABLE")
                        body = bytearray()
                        for chunk in response.iter_bytes():
                            body.extend(chunk)
                            if time.monotonic() > deadline:
                                raise ModelFailure("MODEL_TIMEOUT")
                            if len(body) > 65536:
                                raise ModelFailure("MODEL_RESPONSE_INVALID")
                        try:
                            return json.loads(body)
                        except (ValueError, UnicodeError):
                            raise ModelFailure("MODEL_RESPONSE_INVALID") from None
                except httpx.TimeoutException:
                    raise ModelFailure("MODEL_TIMEOUT") from None
                except httpx.RequestError:
                    if attempt == settings.max_retries:
                        raise ModelFailure("MODEL_UNAVAILABLE") from None


class LocalTransformersAdapter:
    def __init__(self, settings: ModelSettings):
        self.settings = settings

    def predict(self, image: bytes):
        # A process provides an enforceable timeout, including imports/model loading.
        # Only pretrained weights are cached. Image bytes travel through stdin, never disk.
        env = os.environ.copy()
        env.update(HF_HUB_OFFLINE="1", HF_HUB_DISABLE_PROGRESS_BARS="1")
        try:
            result = subprocess.run(
                [sys.executable, "-m", "app.services.local_model_worker",
                 self.settings.model_id, self.settings.revision],
                input=image, capture_output=True, timeout=self.settings.timeout,
                cwd=Path(__file__).resolve().parents[2], env=env,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
            )
        except subprocess.TimeoutExpired:
            raise ModelFailure("MODEL_TIMEOUT") from None
        if result.returncode == 2:
            raise ModelFailure("MODEL_RESPONSE_INVALID")
        if result.returncode:
            raise ModelFailure("MODEL_UNAVAILABLE")
        try:
            return json.loads(result.stdout)
        except (ValueError, UnicodeError):
            raise ModelFailure("MODEL_RESPONSE_INVALID") from None


class MockAdapter:
    def predict(self, image: bytes):
        # Deliberately non-medical labels; this does not inspect image content.
        return [{"label": "DEMO_PATTERN_A", "score": 0.6},
                {"label": "DEMO_PATTERN_B", "score": 0.4}]


def analyze_image(image_bytes: bytes, content_type: str = "image/png",
                  on_start: Callable[[str], None] | None = None) -> ImageModelResult:
    """Called by screening ONLY after a quality pass. All failures are structured."""
    settings = ModelSettings()
    try:
        settings = ModelSettings.from_env()
    except (ValueError, TypeError):
        return failure(settings, "MODEL_CONFIGURATION_ERROR")
    if not settings.enabled:
        return failure(settings, "MODEL_DISABLED")
    if settings.mode not in {"mock", "local", "huggingface"}:
        return failure(settings, "MODEL_CONFIGURATION_ERROR")
    if not settings.model_id or not settings.revision:
        return failure(settings, "MODEL_CONFIGURATION_ERROR")
    if settings.mode == "huggingface":
        if not settings.token:
            return failure(settings, "MODEL_TOKEN_MISSING")
        url = urlparse(settings.api_url)
        if url.scheme != "https" or not url.hostname or url.username or url.password:
            return failure(settings, "MODEL_CONFIGURATION_ERROR")
    try:
        # Normalize to RGB-equivalent PNG and strip metadata before either adapter.
        # This is the same bounded decoder/alpha handling used by the quality check.
        pixels = decode_image(image_bytes, content_type)
        ok, encoded = cv2.imencode(".png", pixels)
        if not ok:
            raise ModelFailure("MODEL_UNSUPPORTED_IMAGE")
        adapter: ClassifierAdapter = (
            MockAdapter() if settings.mode == "mock" else
            LocalTransformersAdapter(settings) if settings.mode == "local" else
            HuggingFaceAdapter(settings)
        )
        if on_start:
            on_start("model_demo" if settings.mode == "mock" else "model_analyzing")
        raw = adapter.predict(encoded.tobytes())
        allowed = {"DEMO_PATTERN_A", "DEMO_PATTERN_B"} if settings.mode == "mock" else set(LABELS)
        if not isinstance(raw, list) or len(raw) != len(allowed):
            raise ModelFailure("MODEL_RESPONSE_INVALID")
        predictions = [Prediction.model_validate(item) for item in raw]
        labels = [p.label for p in predictions]
        if len(set(labels)) != len(labels) or not set(labels) <= allowed:
            raise ModelFailure("MODEL_RESPONSE_INVALID")
        if abs(sum(p.score for p in predictions) - 1.0) > 1e-6:
            raise ModelFailure("MODEL_RESPONSE_INVALID")
        predictions.sort(key=lambda p: p.score, reverse=True)
        return ImageModelResult(
            model_name="clinsure-demo-fake" if settings.mode == "mock" else settings.model_id,
            model_revision="demo" if settings.mode == "mock" else settings.revision,
            mode=settings.mode, is_mock=settings.mode == "mock",
            top_prediction=predictions[0].label, confidence=predictions[0].score,
            predictions=predictions, inference_success=True,
            reason_codes=["MODEL_MOCK" if settings.mode == "mock" else "MODEL_SUCCESS"],
        )
    except ImageValidationError:
        return failure(settings, "MODEL_UNSUPPORTED_IMAGE")
    except ValidationError:
        return failure(settings, "MODEL_RESPONSE_INVALID")
    except ModelFailure as exc:
        return failure(settings, exc.code)
    except Exception:
        # Never return/log vendor text, image bytes or credentials.
        return failure(settings, "MODEL_ERROR")


def failure(settings: ModelSettings, code: str) -> ImageModelResult:
    return ImageModelResult(model_name=settings.model_id, model_revision=settings.revision,
                            mode=settings.mode, is_mock=settings.mode == "mock",
                            error=code, reason_codes=[code])
