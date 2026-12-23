from uuid import UUID
from fastapi import APIRouter, Query
from app.models.audit import AuditRecord, CaseRecord, FollowUpRecord, FollowUpStatus, FollowUpUpdate
from app.models.referral import ReferralLevel
from app.services import case_store

router = APIRouter(prefix="/api", tags=["Demo audit and follow-up"])


@router.get("/cases")
@router.get("/follow-ups")
def cases(referral_level: ReferralLevel | None = None, human_review_required: bool | None = None,
          follow_up_status: FollowUpStatus | None = None,
          limit: int = Query(default=50, ge=1, le=100), offset: int = Query(default=0, ge=0)):
    return case_store.list_cases(referral_level, human_review_required, follow_up_status, limit, offset)


@router.get("/demo-metrics")
def metrics():
    return case_store.metrics()


@router.get("/cases/{case_id}", response_model=CaseRecord)
def case(case_id: UUID):
    return case_store.get_case(case_id)


@router.get("/cases/{case_id}/audit", response_model=AuditRecord)
def audit(case_id: UUID):
    return case_store.get_audit(case_id)


@router.patch("/follow-ups/{case_id}", response_model=FollowUpRecord)
def follow_up(case_id: UUID, update: FollowUpUpdate):
    return case_store.update_follow_up(case_id, update)
