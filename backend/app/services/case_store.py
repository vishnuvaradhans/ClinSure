"""Local SQLite demo store. Decisions are append-only; follow-up is independently mutable."""
from contextlib import contextmanager
from datetime import datetime, timezone
import os
from pathlib import Path
import sqlite3

from pydantic import ValidationError
from app.models.audit import AuditRecord, CaseRecord, FollowUpRecord, FollowUpStatus, FollowUpUpdate
from app.services.audit_service import build_audit


class StoreError(Exception):
    def __init__(self, code="DATABASE_UNAVAILABLE", status=503):
        self.code, self.status = code, status
        super().__init__(code)


DEFAULT_PATH = Path(__file__).resolve().parents[2] / "data" / "clinsure-demo.sqlite3"


def database_path():
    return Path(os.getenv("CLINSURE_DB_PATH", str(DEFAULT_PATH))).expanduser().resolve()


SCHEMA = """
CREATE TABLE IF NOT EXISTS voice_attempts (
 attempt_id TEXT PRIMARY KEY, created_at TEXT NOT NULL,
 stt_status TEXT NOT NULL CHECK(stt_status IN ('SUCCESS','FAILED')),
 language TEXT, error_code TEXT, is_mock INTEGER NOT NULL CHECK(is_mock IN (0,1))
);
CREATE TRIGGER IF NOT EXISTS immutable_voice_update BEFORE UPDATE ON voice_attempts
 BEGIN SELECT RAISE(ABORT, 'Immutable voice attempt'); END;
CREATE TRIGGER IF NOT EXISTS immutable_voice_delete BEFORE DELETE ON voice_attempts
 BEGIN SELECT RAISE(ABORT, 'Immutable voice attempt'); END;
CREATE TABLE IF NOT EXISTS screening_cases (
 case_id TEXT PRIMARY KEY, created_at TEXT NOT NULL, referral_level TEXT,
 human_review_required INTEGER NOT NULL CHECK(human_review_required IN (0,1)),
 status TEXT NOT NULL, is_seeded INTEGER NOT NULL CHECK(is_seeded IN (0,1)), scenario TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS audit_records (
 case_id TEXT PRIMARY KEY REFERENCES screening_cases(case_id), payload TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS follow_ups (
 case_id TEXT PRIMARY KEY REFERENCES screening_cases(case_id),
 follow_up_status TEXT NOT NULL CHECK(follow_up_status IN ('PENDING_REVIEW','REVIEWED','REFERRED','FOLLOW_UP_REQUIRED','CLOSED')),
 note TEXT NOT NULL CHECK(length(note)<=500), updated_at TEXT NOT NULL,
 revision INTEGER NOT NULL CHECK(revision>=1)
);
CREATE TRIGGER IF NOT EXISTS immutable_cases_update BEFORE UPDATE ON screening_cases
 BEGIN SELECT RAISE(ABORT, 'Immutable screening decision'); END;
CREATE TRIGGER IF NOT EXISTS immutable_cases_delete BEFORE DELETE ON screening_cases
 BEGIN SELECT RAISE(ABORT, 'Immutable screening decision'); END;
CREATE TRIGGER IF NOT EXISTS immutable_audit_update BEFORE UPDATE ON audit_records
 BEGIN SELECT RAISE(ABORT, 'Immutable audit'); END;
CREATE TRIGGER IF NOT EXISTS immutable_audit_delete BEFORE DELETE ON audit_records
 BEGIN SELECT RAISE(ABORT, 'Immutable audit'); END;
"""


@contextmanager
def connection():
    db = None
    try:
        path = database_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        db = sqlite3.connect(path, timeout=3)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        db.executescript(SCHEMA)
        with db:
            yield db
    except StoreError:
        raise
    except (sqlite3.Error, OSError):
        raise StoreError() from None
    finally:
        if db is not None:
            db.close()


def initialize():
    with connection():
        pass


def save_result(result, *, is_seeded=False, scenario="Submitted demo screening", follow_up_status=FollowUpStatus.PENDING_REVIEW, note=""):
    audit = build_audit(result)
    key = str(result.case_id)
    with connection() as db:
        try:
            db.execute("INSERT INTO screening_cases VALUES (?,?,?,?,?,?,?)", (key, result.created_at.isoformat(),
                result.referral_level.value if result.referral_level else None, int(result.human_review_required),
                result.status.value, int(is_seeded), scenario))
        except sqlite3.IntegrityError:
            raise StoreError("DUPLICATE_CASE_ID", 409) from None
        db.execute("INSERT INTO audit_records VALUES (?,?)", (key, audit.model_dump_json()))
        db.execute("INSERT INTO follow_ups VALUES (?,?,?,?,?)", (key, follow_up_status.value, note,
            datetime.now(timezone.utc).isoformat(), 1))


CASE_SELECT = """SELECT c.*, f.follow_up_status, f.note, f.updated_at, f.revision
FROM screening_cases c LEFT JOIN follow_ups f ON c.case_id=f.case_id"""


def decode_case(row):
    try:
        if row["human_review_required"] not in (0, 1) or row["is_seeded"] not in (0, 1):
            raise ValueError()
        follow_up = FollowUpRecord(case_id=row["case_id"], follow_up_status=row["follow_up_status"],
            note=row["note"], updated_at=row["updated_at"], revision=row["revision"])
        case = CaseRecord(case_id=row["case_id"], created_at=row["created_at"], referral_level=row["referral_level"],
            human_review_required=bool(row["human_review_required"]), status=row["status"],
            is_seeded=bool(row["is_seeded"]), scenario=row["scenario"], follow_up=follow_up)
        if (case.status == "completed") != (case.referral_level is not None):
            raise ValueError()
        if case.status not in {"completed", "image_retake_required"}:
            raise ValueError()
        return case
    except (ValidationError, ValueError, TypeError):
        raise StoreError("STORED_DATA_INVALID", 503) from None


def list_cases(referral_level=None, human_review_required=None, follow_up_status=None, limit=50, offset=0):
    clauses, values = [], []
    for column, value in [("c.referral_level", referral_level), ("c.human_review_required", human_review_required), ("f.follow_up_status", follow_up_status)]:
        if value is not None:
            clauses.append(column + "=?")
            values.append(value)
    where = " WHERE " + " AND ".join(clauses) if clauses else ""
    with connection() as db:
        total = db.execute("SELECT count(*) FROM screening_cases c LEFT JOIN follow_ups f ON c.case_id=f.case_id"+where, values).fetchone()[0]
        rows = db.execute(CASE_SELECT + where + " ORDER BY c.created_at DESC, c.case_id LIMIT ? OFFSET ?", [*values, limit, offset]).fetchall()
        return {"items": [decode_case(row) for row in rows], "total": total, "limit": limit, "offset": offset}


def get_case(case_id):
    with connection() as db:
        row = db.execute(CASE_SELECT + " WHERE c.case_id=?", (str(case_id),)).fetchone()
        if row is None:
            raise StoreError("CASE_NOT_FOUND", 404)
        return decode_case(row)


def get_audit(case_id):
    case = get_case(case_id)
    with connection() as db:
        row = db.execute("SELECT payload FROM audit_records WHERE case_id=?", (str(case_id),)).fetchone()
        if row is None:
            raise StoreError("AUDIT_UNAVAILABLE", 404)
        try:
            audit = AuditRecord.model_validate_json(row[0])
            if audit != build_audit(audit.result) or audit.case_id != case.case_id or audit.timestamp != case.created_at or audit.final_referral != case.referral_level or audit.human_review_required != case.human_review_required or audit.result.status != case.status:
                raise ValueError()
            return audit
        except (ValidationError, ValueError, TypeError, AttributeError):
            raise StoreError("STORED_DATA_INVALID", 503) from None


def update_follow_up(case_id, update: FollowUpUpdate):
    get_case(case_id)
    with connection() as db:
        row = db.execute("""UPDATE follow_ups SET follow_up_status=?, note=?, updated_at=?, revision=revision+1
            WHERE case_id=? AND revision=? RETURNING *""", (update.follow_up_status.value, update.note,
            datetime.now(timezone.utc).isoformat(), str(case_id), update.revision)).fetchone()
        if row is None:
            raise StoreError("FOLLOW_UP_CONFLICT", 409)
        return FollowUpRecord(**dict(row))


def metrics():
    with connection() as db:
        row = db.execute("""SELECT count(*) AS total_cases,
          coalesce(sum(c.referral_level='PRIORITY_REVIEW'),0) AS priority_reviews,
          coalesce(sum(c.human_review_required),0) AS human_reviews,
          coalesce(sum(f.follow_up_status IN ('PENDING_REVIEW','FOLLOW_UP_REQUIRED')),0) AS pending_follow_ups
          FROM screening_cases c JOIN follow_ups f ON c.case_id=f.case_id""").fetchone()
        return {**dict(row), "data_label": "PROTOTYPE / DEMO METRICS"}


def save_voice_attempt(result):
    """Best-effort metadata only; a failed STT attempt never creates a screening."""
    from uuid import uuid4
    try:
        with connection() as db:
            db.execute("INSERT INTO voice_attempts VALUES (?,?,?,?,?,?)", (str(uuid4()),
                datetime.now(timezone.utc).isoformat(), "SUCCESS" if result.success else "FAILED",
                result.language, result.error, int(result.is_mock)))
        return "saved"
    except StoreError:
        return "unavailable"
