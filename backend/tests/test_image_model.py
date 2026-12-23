import json
import subprocess
from unittest.mock import patch

import httpx
import pytest

from app.config.image_model import LABELS, ModelSettings
from app.services.image_model import analyze_image, LocalTransformersAdapter
from tests.image_samples import image_bytes
from tests.test_image_api import client, upload
from tests.test_triage import payload


def enable(monkeypatch, mode="huggingface"):
    monkeypatch.setenv("ENABLE_IMAGE_MODEL", "true")
    monkeypatch.setenv("MODEL_MODE", mode)
    monkeypatch.setenv("HUGGINGFACE_API_TOKEN", "fake-test-token")
    monkeypatch.setenv("HUGGINGFACE_API_URL", "https://model.example.test")


def remote(monkeypatch, handler):
    original = httpx.Client
    monkeypatch.setattr("app.services.image_model.httpx.Client",
                        lambda **kwargs: original(transport=httpx.MockTransport(handler), **kwargs))


def test_success_sorts_scores_and_sends_only_normalized_image(monkeypatch):
    enable(monkeypatch)
    def handler(request):
        assert request.headers["content-type"] == "image/png"
        assert request.headers["authorization"] == "Bearer fake-test-token"
        assert request.content.startswith(b"\x89PNG")
        assert b"patient_id" not in request.content
        return httpx.Response(200, json=[{"label": LABELS[0], "score": .2}, {"label": LABELS[1], "score": .8}])
    remote(monkeypatch, handler)
    result = analyze_image(image_bytes())
    assert result.inference_success and result.error is None
    assert result.top_prediction == LABELS[1] and result.confidence == .8
    assert [p.score for p in result.predictions] == [.8, .2]
    assert result.reason_codes == ["MODEL_SUCCESS"]
    assert not result.is_mock


@pytest.mark.parametrize("raw", [None, {}, [], "medical text", [{"label": LABELS[0], "score": 1.2}],
    [{"label": LABELS[0], "score": "0.5"}], [{"label": LABELS[0], "score": True}],
    [{"label": "unknown", "score": .5}], [{"label": LABELS[0], "score": .5, "advice": "bad"}],
    [{"label": LABELS[0], "score": .5}] * 2,
    [{"label": LABELS[0], "score": 0}],
    [{"label": LABELS[0], "score": .8}, {"label": LABELS[1], "score": .8}],
])
def test_malformed_responses(monkeypatch, raw):
    enable(monkeypatch)
    remote(monkeypatch, lambda request: httpx.Response(200, json=raw))
    result = analyze_image(image_bytes())
    assert result.error == "MODEL_RESPONSE_INVALID"
    assert result.predictions == [] and result.confidence is None


@pytest.mark.parametrize("body", [b"not-json", b'[{"label":"Melanoma","score":NaN}]', b"x" * 65537], ids=["invalid-json", "nan", "oversize"])
def test_unreadable_or_unbounded_response(monkeypatch, body):
    enable(monkeypatch)
    remote(monkeypatch, lambda request: httpx.Response(200, content=body))
    assert analyze_image(image_bytes()).error == "MODEL_RESPONSE_INVALID"


@pytest.mark.parametrize("status,code", [(503,"MODEL_UNAVAILABLE"),(401,"MODEL_UNAVAILABLE"),(302,"MODEL_UNAVAILABLE"),(415,"MODEL_UNSUPPORTED_IMAGE")])
def test_http_failures(monkeypatch, status, code):
    enable(monkeypatch)
    remote(monkeypatch, lambda request: httpx.Response(status))
    result = analyze_image(image_bytes())
    assert result.error == code and not result.inference_success
    assert result.top_prediction is None and result.predictions == []


@pytest.mark.parametrize("exception,code", [(httpx.ReadTimeout("secret"), "MODEL_TIMEOUT"),
    (httpx.ConnectError("secret"), "MODEL_UNAVAILABLE"), (RuntimeError("secret"), "MODEL_ERROR")])
def test_exception_mapping_never_exposes_vendor_details(monkeypatch, exception, code):
    enable(monkeypatch)
    def handler(request): raise exception
    remote(monkeypatch, handler)
    result = analyze_image(image_bytes())
    assert result.error == code
    assert "secret" not in result.model_dump_json()


def test_retry_is_bounded(monkeypatch):
    enable(monkeypatch)
    monkeypatch.setenv("MODEL_MAX_RETRIES", "2")
    calls = []
    def handler(request):
        calls.append(request)
        return httpx.Response(503)
    remote(monkeypatch, handler)
    assert analyze_image(image_bytes()).error == "MODEL_UNAVAILABLE"
    assert len(calls) == 3


@pytest.mark.parametrize("kind,code", [("disabled","MODEL_DISABLED"),("token","MODEL_TOKEN_MISSING"),
    ("url","MODEL_CONFIGURATION_ERROR"),("mode","MODEL_CONFIGURATION_ERROR"),("timeout","MODEL_CONFIGURATION_ERROR")])
def test_no_external_call_for_disabled_or_bad_configuration(monkeypatch, kind, code):
    enable(monkeypatch)
    key, value = {"disabled": ("ENABLE_IMAGE_MODEL","false"), "token": ("HUGGINGFACE_API_TOKEN",""),
                  "url": ("HUGGINGFACE_API_URL","http://insecure.example"), "mode": ("MODEL_MODE","unknown"),
                  "timeout": ("MODEL_TIMEOUT_SECONDS","NaN")}[kind]
    monkeypatch.setenv(key, value)
    with patch("app.services.image_model.HuggingFaceAdapter.predict") as call:
        result = analyze_image(image_bytes())
    call.assert_not_called()
    assert result.error == code


def test_corrupt_image_does_not_reach_adapter(monkeypatch):
    enable(monkeypatch)
    with patch("app.services.image_model.HuggingFaceAdapter.predict") as call:
        assert analyze_image(b"invalid").error == "MODEL_UNSUPPORTED_IMAGE"
    call.assert_not_called()


def test_mock_is_explicit_and_nonmedical(monkeypatch):
    enable(monkeypatch, "mock")
    result = analyze_image(image_bytes())
    assert result.is_mock and result.model_name == "clinsure-demo-fake"
    assert result.reason_codes == ["MODEL_MOCK"]
    assert all(p.label.startswith("DEMO_") for p in result.predictions)


def test_local_timeout_kills_bounded_process(monkeypatch):
    enable(monkeypatch, "local")
    with patch("app.services.image_model.subprocess.run", side_effect=subprocess.TimeoutExpired("worker", 45)):
        assert analyze_image(image_bytes()).error == "MODEL_TIMEOUT"


def test_local_missing_dependencies_or_cache(monkeypatch):
    enable(monkeypatch, "local")
    with patch("app.services.image_model.subprocess.run", return_value=subprocess.CompletedProcess([], 1, b"", b"private")):
        assert analyze_image(image_bytes()).error == "MODEL_UNAVAILABLE"


@pytest.mark.parametrize("kind", ["dark", "blurred", "small", "bright", "low-contrast"])
def test_quality_rejection_never_calls_model(kind):
    with patch("app.services.screening.analyze_model") as model:
        result = upload(image_bytes(kind, size=64 if kind == "small" else 512)).json()
    model.assert_not_called()
    assert result["status"] == "image_retake_required"
    assert result["model_outputs"] is None


def test_quality_pass_reaches_model_and_low_score_adds_safety_review(monkeypatch):
    enable(monkeypatch)
    remote(monkeypatch, lambda request: httpx.Response(200, json=[{"label": label, "score": 1/2} for label in LABELS]))
    baseline = client.post("/api/screening", json=payload()).json()
    result = upload().json()
    assert result["model_outputs"]["inference_success"]
    assert result["model_confidence"] == pytest.approx(1/2)
    assert len(result["model_outputs"]["predictions"]) == 2
    assert result["safety"]["questionnaire_referral_level"] == baseline["referral_level"]
    assert result["safety"]["questionnaire_reason_codes"] == baseline["reason_codes"]
    assert result["referral_level"] == "HUMAN_REVIEW"
    assert result["human_review_required"] is True


def test_model_failure_preserves_questionnaire_referral(monkeypatch):
    enable(monkeypatch)
    remote(monkeypatch, lambda request: httpx.Response(503))
    result = upload(questionnaire=payload(bleeding=True)).json()
    assert result["referral_level"] == "PRIORITY_REVIEW"
    assert result["model_outputs"]["error"] == "MODEL_UNAVAILABLE"
    assert "MODEL_UNAVAILABLE" in result["reason_codes"]
    assert result["human_review_required"] is True


@pytest.mark.parametrize("kind,expected", [("clear",["quality_checking","quality_passed","model_demo"]), ("dark",["quality_checking"])])
def test_stream_has_real_gate_order(monkeypatch, kind, expected):
    enable(monkeypatch,"mock")
    response = client.post("/api/screening", headers={"Accept":"application/x-ndjson"},
        data={"questionnaire":json.dumps(payload())}, files={"image":("demo.png",image_bytes(kind),"image/png")})
    events = [json.loads(line) for line in response.text.splitlines()]
    assert response.headers["content-type"].startswith("application/x-ndjson")
    assert [e["stage"] for e in events if e["type"] == "progress"] == expected
    assert events[-1]["type"] == "result"


def test_stream_invalid_image_safe_error():
    response = client.post("/api/screening", headers={"Accept":"application/x-ndjson"},
        data={"questionnaire":json.dumps(payload())}, files={"image":("demo.png",b"invalid","image/png")})
    events = [json.loads(line) for line in response.text.splitlines()]
    assert events[-1]["type"] == "error" and events[-1]["code"] == "IMAGE_CORRUPTED"
    assert not any(e.get("stage", "").startswith("model") for e in events)
