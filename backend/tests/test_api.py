from datetime import datetime, timedelta
from uuid import UUID

import pytest
from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)
VALID = {"patient_id": "demo-001", "symptoms": {"description": "Sample symptom description", "duration_days": 3}}


def test_infrastructure():
    assert client.get("/").json() == {"name": "ClinSure", "status": "running", "version": "0.1.0"}
    assert client.get("/api/health").json() == {"status": "healthy"}


def test_legacy_request_preserves_contract_and_routes_missing_answers_to_review():
    response = client.post("/api/screening", json=VALID)
    assert response.status_code == 200
    result = response.json()
    assert set(result) == {"case_id", "status", "referral_level", "human_review_required", "reason_codes", "message", "image_quality", "model_confidence", "model_outputs", "created_at", "uncertainty", "contradiction", "safety", "persistence", "input_metadata"}
    assert UUID(result["case_id"]).version == 4
    assert result["status"] == "completed"
    assert result["human_review_required"] is True
    assert result["referral_level"] == "HUMAN_REVIEW"
    assert result["reason_codes"] == ["INCOMPLETE_QUESTIONNAIRE"]
    for field in ["image_quality", "model_confidence", "model_outputs"]:
        assert result[field] is None
    assert result["message"] == "Some questionnaire information is missing. A healthcare professional should review this case."
    assert datetime.fromisoformat(result["created_at"]).utcoffset() == timedelta(0)
    assert client.post("/api/screening", json=VALID).json()["case_id"] != result["case_id"]


@pytest.mark.parametrize("payload", [
    {}, {**VALID, "patient_id": "   "},
    {**VALID, "symptoms": {"description": " ", "duration_days": 1}},
    *[{**VALID, "symptoms": {"description": "Sample", "duration_days": value}} for value in [-1, 1.5, True, "3"]],
    {**VALID, "diagnosis": "unsupported"},
    {**VALID, "symptoms": {"description": "Sample"}},
])
def test_invalid_requests(payload):
    assert client.post("/api/screening", json=payload).status_code == 422


def test_malformed_json():
    assert client.post("/api/screening", content="{", headers={"Content-Type": "application/json"}).status_code == 422


def test_cors():
    headers = {"Origin": "http://localhost:5173", "Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "content-type"}
    response = client.options("/api/screening", headers=headers)
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == headers["Origin"]
    headers["Origin"] = "https://untrusted.example"
    assert "access-control-allow-origin" not in client.options("/api/screening", headers=headers).headers
