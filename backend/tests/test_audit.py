import json
import sqlite3
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.models.audit import FollowUpStatus, FollowUpUpdate
from app.models.screening import ScreeningRequest
from app.services import case_store
from app.services.audit_service import build_audit
from app.services.demo_seed import seed_demo
from app.services.recorded_screening import receive_and_record
from app.services.screening import receive_screening
from tests.test_triage import payload
from tests.image_samples import image_bytes

client = TestClient(app)


def submit(**answers):
    response = client.post("/api/screening", json=payload(**answers))
    assert response.status_code == 200
    return response.json()


def test_completed_case_records_actual_decision_and_separate_follow_up():
    result = submit(bleeding=True)
    assert result["persistence"] == "saved"
    key = result["case_id"]
    case = client.get(f"/api/cases/{key}").json()
    audit = client.get(f"/api/cases/{key}/audit").json()
    assert audit["final_referral"] == result["referral_level"] == "PRIORITY_REVIEW"
    assert audit["result"] == {**result, "persistence": None}
    assert audit["questionnaire_referral"] == "PRIORITY_REVIEW"
    assert "BLEEDING_PRESENT" in audit["reason_codes"]
    assert case["follow_up"]["follow_up_status"] == "PENDING_REVIEW"
    assert case["is_seeded"] is False
    assert case["data_label"] == "DEMO / FICTIONAL DATA"
    assert client.get("/api/follow-ups").json()["items"][0] == case


def test_update_follow_up_never_changes_original_audit_or_referral():
    result = submit(bleeding=True)
    key = result["case_id"]
    before = client.get(f"/api/cases/{key}/audit").content
    for revision,status in enumerate(FollowUpStatus, start=1):
        update = client.patch(f"/api/follow-ups/{key}", json={"follow_up_status":status.value,"note":"Fictional workflow note", "revision":revision})
        assert update.status_code == 200
        assert update.json()["revision"] == revision + 1
        assert client.get(f"/api/cases/{key}/audit").content == before
        assert client.get(f"/api/cases/{key}").json()["referral_level"] == "PRIORITY_REVIEW"
    stale = client.patch(f"/api/follow-ups/{key}", json={"follow_up_status":"CLOSED","note":"stale","revision":1})
    assert stale.status_code == 409


@pytest.mark.parametrize("changes", [
    {"follow_up_status":"DIAGNOSED"}, {"note":"x"*501}, {"revision":0}, {"revision":True},
    {"referral_level":"SELF_CARE"}, {"human_review_required":False}, {"note":None},
])
def test_follow_up_rejects_invalid_or_decision_fields(changes):
    key=submit()["case_id"]
    response=client.patch(f"/api/follow-ups/{key}", json={"follow_up_status":"CLOSED","note":"","revision":1,**changes})
    assert response.status_code==422


def test_unknown_case_and_audit_have_safe_404():
    key=uuid4()
    assert client.get(f"/api/cases/{key}").status_code==404
    assert client.get(f"/api/cases/{key}/audit").status_code==404
    assert client.patch(f"/api/follow-ups/{key}",json={"follow_up_status":"CLOSED","note":"","revision":1}).status_code==404
    assert client.get("/api/cases/not-a-uuid").status_code==422


def test_seed_idempotence_labels_scenarios_and_real_safety(monkeypatch):
    assert seed_demo()==5
    items=case_store.list_cases()["items"]
    assert len(items)==5 and all(c.is_seeded and c.data_label=="DEMO / FICTIONAL DATA" for c in items)
    uncertain=next(c for c in items if c.scenario=="Uncertain demo image signal")
    audit=case_store.get_audit(uncertain.case_id)
    assert audit.human_review_required and audit.final_referral=="HUMAN_REVIEW"
    assert audit.result.model_outputs.is_mock and audit.model_status=="MOCK"
    assert {"LOW_MODEL_CONFIDENCE","MODEL_DOMAIN_UNCERTAIN","MODEL_MOCK"} <= set(audit.reason_codes)
    case_store.update_follow_up(uncertain.case_id,FollowUpUpdate(follow_up_status="REVIEWED",note="demo edit",revision=1))
    assert seed_demo()==0
    assert case_store.get_case(uncertain.case_id).follow_up.note=="demo edit"
    metrics=case_store.metrics()
    assert metrics["total_cases"]==5 and metrics["priority_reviews"]==1


def test_retake_audit_does_not_invent_skipped_triage_or_model():
    result=receive_and_record(ScreeningRequest.model_validate(payload()),image_bytes("dark"),"image/png")
    audit=case_store.get_audit(result.case_id)
    assert audit.final_referral is None and audit.questionnaire_referral is None
    assert audit.model_status=="SKIPPED_QUALITY_GATE"
    assert audit.uncertainty_status=="SKIPPED_QUALITY_GATE"
    assert {"IMAGE_TOO_DARK","IMAGE_TOO_BLURRY","IMAGE_LOW_CONTRAST"} <= set(audit.reason_codes)
    assert next(s for s in audit.timeline if s.stage=="Human review").status=="NOT_ASSESSED"


def test_image_reasons_preserved_and_raw_input_not_stored(monkeypatch):
    monkeypatch.setenv("HUGGINGFACE_API_TOKEN","SECRET_TOKEN_MARKER")
    request=payload(bleeding=True)
    request["patient_id"]="PRIVATE_PATIENT_ID_MARKER"
    request["symptoms"]["description"]="PRIVATE_DESCRIPTION_MARKER"
    pixels=image_bytes()
    result=receive_and_record(ScreeningRequest.model_validate(request),pixels,"image/png")
    audit=case_store.get_audit(result.case_id)
    assert audit.human_review_required
    for source in ["questionnaire","model","uncertainty","comparison","safety","final"]:
        assert any(r.source==source for r in audit.reasons)
    raw=case_store.database_path().read_bytes()
    assert pixels not in raw
    assert all(secret not in raw for secret in [b"PRIVATE_PATIENT_ID_MARKER",b"PRIVATE_DESCRIPTION_MARKER",b"SECRET_TOKEN_MARKER"])
    with case_store.connection() as db:
        assert all(row[2]!="BLOB" for table in ["screening_cases","audit_records","follow_ups"] for row in db.execute(f"PRAGMA table_info({table})"))


def test_duplicate_cannot_overwrite_or_partially_write():
    result=receive_and_record(ScreeningRequest.model_validate(payload()))
    original=case_store.get_audit(result.case_id)
    with pytest.raises(case_store.StoreError,match="DUPLICATE_CASE_ID"):
        case_store.save_result(result)
    assert case_store.get_audit(result.case_id)==original
    assert case_store.list_cases()["total"]==1


def test_database_enforces_original_immutability():
    result=receive_and_record(ScreeningRequest.model_validate(payload()))
    with sqlite3.connect(case_store.database_path()) as db:
        for sql in ["UPDATE screening_cases SET referral_level='SELF_CARE'", "DELETE FROM screening_cases", "UPDATE audit_records SET payload='{}'", "DELETE FROM audit_records"]:
            with pytest.raises(sqlite3.IntegrityError):
                db.execute(sql)
    assert case_store.get_audit(result.case_id).final_referral==result.referral_level


def test_unavailable_storage_preserves_priority_and_reports_not_saved(monkeypatch,tmp_path):
    blocked=tmp_path/"not-a-directory"
    blocked.write_text("file")
    monkeypatch.setenv("CLINSURE_DB_PATH",str(blocked/"db.sqlite3"))
    result=submit(bleeding=True)
    assert result["persistence"]=="unavailable" and result["referral_level"]=="PRIORITY_REVIEW"
    response=client.get("/api/cases")
    assert response.status_code==503 and response.json()["detail"]["code"]=="DATABASE_UNAVAILABLE"
    assert str(blocked) not in response.text


def test_corrupt_database_safe_error(monkeypatch,tmp_path):
    path=tmp_path/"broken.sqlite3"
    path.write_bytes(b"not sqlite")
    monkeypatch.setenv("CLINSURE_DB_PATH",str(path))
    assert client.get("/api/cases").status_code==503


@pytest.mark.parametrize("kind",["missing","malformed","inconsistent"])
def test_unavailable_or_malformed_audit_is_not_fabricated(kind):
    result=submit()
    key=result["case_id"]
    before=client.get(f"/api/cases/{key}/audit").json()
    with sqlite3.connect(case_store.database_path()) as db:
        if kind=="missing":
            db.execute("DROP TRIGGER immutable_audit_delete")
            db.execute("DELETE FROM audit_records")
        else:
            db.execute("DROP TRIGGER immutable_audit_update")
            data="{}" if kind=="malformed" else json.dumps({**before,"final_referral":"PRIORITY_REVIEW"})
            db.execute("UPDATE audit_records SET payload=?",(data,))
    response=client.get(f"/api/cases/{key}/audit")
    assert response.status_code==(404 if kind=="missing" else 503)


def test_filters_pagination_and_metrics():
    seed_demo()
    response=client.get("/api/cases",params={"human_review_required":"true"}).json()
    assert response["total"]==1 and all(c["human_review_required"] for c in response["items"])
    assert client.get("/api/cases",params={"referral_level":"PRIORITY_REVIEW"}).json()["total"]==1
    assert client.get("/api/cases",params={"follow_up_status":"CLOSED"}).json()["total"]==1
    first=client.get("/api/cases?limit=2").json()
    second=client.get("/api/cases?limit=2&offset=2").json()
    assert not {c["case_id"] for c in first["items"]}&{c["case_id"] for c in second["items"]}
    assert client.get("/api/cases?limit=1000").status_code==422


def test_stream_result_is_saved_without_changing_progress_order():
    response=client.post("/api/screening",json=payload(),headers={"Accept":"application/x-ndjson"})
    events=[json.loads(line) for line in response.text.splitlines()]
    result=events[-1]["result"]
    assert result["persistence"]=="saved"
    assert client.get(f'/api/cases/{result["case_id"]}/audit').status_code==200


@pytest.mark.parametrize("answers",[{}, {"pain":True}, {"swelling":True,"fever":True}, {"bleeding":True}])
def test_persistence_preserves_every_original_decision_field(answers):
    request=ScreeningRequest.model_validate(payload(**answers))
    original=receive_screening(request)
    saved=receive_and_record(request)
    assert saved.model_dump(exclude={"case_id","created_at","persistence"})==original.model_dump(exclude={"case_id","created_at","persistence"})


def test_cors_accepts_follow_up_patch_only_from_existing_origins():
    response=client.options("/api/follow-ups/anything",headers={"Origin":"http://127.0.0.1:5173","Access-Control-Request-Method":"PATCH","Access-Control-Request-Headers":"content-type"})
    assert response.status_code==200
    assert "PATCH" in response.headers["access-control-allow-methods"]


def test_legacy_domain_description_still_reconstructs(monkeypatch):
    monkeypatch.setenv("ENABLE_IMAGE_MODEL", "true")
    monkeypatch.setenv("MODEL_MODE", "mock")
    result = receive_screening(ScreeningRequest.model_validate(payload()), image_bytes(), "image/png")
    legacy = result.model_copy(update={"safety": result.safety.model_copy(update={"policy_version":"phase5-v1"})})
    case_store.save_result(legacy)
    audit = case_store.get_audit(str(legacy.case_id))
    assert any("dermoscopic research model" in r.description for r in audit.reasons)
    assert all("dermoscopic research model" not in r.description for r in build_audit(result).reasons)
