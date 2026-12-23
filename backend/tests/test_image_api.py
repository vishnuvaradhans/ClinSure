import json
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from app.config.image_quality import MAX_REQUEST_BYTES, MAX_UPLOAD_BYTES
from app.main import app
from tests.image_samples import image_bytes
from tests.test_triage import payload


client = TestClient(app)


def upload(data=None, mime="image/png", questionnaire=None, filename="synthetic.png"):
    return client.post("/api/screening", data={"questionnaire": json.dumps(questionnaire or payload())}, files={"image": (filename, image_bytes() if data is None else data, mime)})


def test_image_pass_preserves_questionnaire_decision():
    body = payload(swelling=True, fever=True)
    baseline = client.post("/api/screening", json=body).json()
    response = upload(questionnaire=body)
    assert response.status_code == 200
    result = response.json()
    for key in ["status", "referral_level", "message"]:
        assert result[key] == baseline[key]
    assert result["human_review_required"] is True
    assert result["safety"]["questionnaire_reason_codes"] == baseline["reason_codes"]
    assert result["image_quality"]["usable"] is True
    assert result["model_outputs"]["error"] == "MODEL_DISABLED"
    assert result["model_confidence"] is None


def test_failed_quality_returns_before_downstream_stages():
    with patch("app.services.screening.triage", side_effect=AssertionError("Downstream stage must not run")) as downstream:
        response = upload(image_bytes("dark"), questionnaire=payload(bleeding=True))
    assert response.status_code == 200
    downstream.assert_not_called()
    result = response.json()
    assert result["status"] == "image_retake_required"
    assert result["referral_level"] is None
    assert result["human_review_required"] is False
    assert result["image_quality"]["usable"] is False
    assert "IMAGE_TOO_DARK" in result["reason_codes"]
    assert result["reason_codes"] == result["image_quality"]["issues"]
    assert result["model_outputs"] is None and result["model_confidence"] is None
    assert "questionnaire alone" in result["message"]


@pytest.mark.parametrize("data,mime,status,code", [
    (b"", "image/png", 422, "IMAGE_INVALID"),
    (b"garbage", "image/png", 422, "IMAGE_CORRUPTED"),
    (b"<svg></svg>", "image/svg+xml", 415, "IMAGE_INVALID"),
    (image_bytes(), "image/jpeg", 415, "IMAGE_INVALID"),
    (b"x" * (MAX_UPLOAD_BYTES + 1), "image/png", 413, "IMAGE_TOO_LARGE"),
], ids=["empty", "corrupt", "svg", "mime-mismatch", "oversize"])
def test_invalid_uploads(data, mime, status, code):
    response = upload(data, mime)
    assert response.status_code == status
    assert response.json()["detail"]["code"] == code


def test_entire_body_limit_and_cors():
    response = client.post("/api/screening", content=b"x" * (MAX_REQUEST_BYTES + 1), headers={"Content-Type": "multipart/form-data; boundary=demo", "Origin": "http://localhost:5173"})
    assert response.status_code == 413
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"


def test_chunked_request_cannot_bypass_body_limit():
    def chunks():
        for _ in range(6):
            yield b"x" * (1024 * 1024)
    response = client.post("/api/screening", content=chunks(), headers={"Content-Type": "application/json"})
    assert response.status_code == 413


def test_missing_image_in_multipart_rejected():
    response = client.post("/api/screening", files={"questionnaire": (None, json.dumps(payload()))})
    assert response.status_code == 422


def test_invalid_questionnaire_with_image_still_rejected():
    response = upload(questionnaire={"patient_id": "demo"})
    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "symptoms"]


def test_malformed_questionnaire_json_rejected():
    response = client.post("/api/screening", data={"questionnaire": "{"}, files={"image": ("x.png", image_bytes(), "image/png")})
    assert response.status_code == 422


def test_multiple_files_rejected():
    response = client.post("/api/screening", data={"questionnaire": json.dumps(payload())}, files=[("image", ("a.png", image_bytes(), "image/png")), ("image", ("b.png", image_bytes(), "image/png"))])
    assert response.status_code == 400


def test_missing_multipart_boundary_rejected():
    assert client.post("/api/screening", content=b"invalid", headers={"Content-Type": "multipart/form-data"}).status_code == 400


def test_filename_is_not_used_as_path_or_format():
    assert upload(filename="../../never-write-this.exe").status_code == 200


def test_unsupported_request_content_type():
    assert client.post("/api/screening", content=b"hello", headers={"Content-Type": "text/plain"}).status_code == 415


def test_openapi_documents_both_media_types_and_typed_quality():
    schema = client.get("/openapi.json").json()
    content = schema["paths"]["/api/screening"]["post"]["requestBody"]["content"]
    assert set(content) == {"application/json", "multipart/form-data"}
    assert content["application/json"]["schema"]["properties"]["symptoms"]["type"] == "object"
    assert "ImageQualityResult" in schema["components"]["schemas"]
