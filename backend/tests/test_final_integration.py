import os
from unittest.mock import patch
import pytest
from app.services import case_store
from scripts.prepare_demo import prepare
from scripts.demo_database import main as reset_demo
from tests.test_safety import model_with_scores


def test_final_mock_scenarios_are_explicit_and_idempotent(monkeypatch):
    monkeypatch.setenv("MODEL_MODE","local")
    rows=prepare("mock")
    assert len(rows)==3 and os.environ["MODEL_MODE"]=="local"
    audits=[case_store.get_audit(row["case_id"]) for row in rows]
    assert audits[0].result.model_outputs.is_mock
    assert audits[1].final_referral=="PRIORITY_REVIEW" and audits[1].human_review_required
    assert audits[2].result.input_metadata.input_method=="VOICE"
    assert audits[2].result.input_metadata.is_mock and audits[2].result.input_metadata.confirmed
    assert all(row["already_saved"] for row in prepare("mock"))
    assert case_store.list_cases()["total"]==8


def test_real_demo_does_not_substitute_mock_after_stt_failure():
    with patch("app.services.screening.analyze_model",return_value=model_with_scores()):
        with pytest.raises(RuntimeError,match="STT demo failed safely"):
            prepare("local",b"bad audio")
    assert all("VOICE" not in case_store.get_audit(c.case_id).result.input_metadata.input_method for c in case_store.list_cases()["items"])


def test_reset_archives_only_demo_database_and_restores_seeds(monkeypatch):
    case_store.initialize()
    path=case_store.database_path()
    monkeypatch.setattr("sys.argv",["demo_database","--reset","--confirm-demo-reset"])
    reset_demo()
    assert len(list(path.parent.glob(path.name+".backup-*")))==1
    assert case_store.list_cases()["total"]==5


def test_reset_refuses_unrelated_file(monkeypatch,tmp_path):
    unrelated=tmp_path/"important.txt";unrelated.write_text("keep me",encoding="utf-8")
    monkeypatch.setenv("CLINSURE_DB_PATH",str(unrelated))
    monkeypatch.setattr("sys.argv",["demo_database","--reset","--confirm-demo-reset"])
    with pytest.raises(SystemExit):reset_demo()
    assert unrelated.read_text(encoding="utf-8")=="keep me"
    assert not list(tmp_path.glob("*.backup-*"))
