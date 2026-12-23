"""Idempotent fictional scenarios evaluated with existing deterministic services."""
from datetime import datetime, timezone
from io import BytesIO
from uuid import NAMESPACE_URL, uuid5
from PIL import Image

from app.models.audit import FollowUpStatus
from app.models.image_model import ImageModelResult, Prediction
from app.models.screening import ScreeningRequest, ScreeningResult, Symptoms
from app.services.screening import receive_screening
from app.services.triage_engine import SIGNAL_CODES, triage
from app.services.uncertainty_engine import assess_uncertainty
from app.services.contradiction_detector import assess_compatibility
from app.services.referral_engine import decide_referral
from app.services.image_quality import analyze_image
from app.services.case_store import StoreError, get_case, save_result


def seed_demo():
    scenarios = [("Routine referral", {"pain": True}, "none", FollowUpStatus.PENDING_REVIEW),
        ("Priority referral", {"bleeding": True}, "none", FollowUpStatus.PENDING_REVIEW),
        ("Uncertain demo image signal", {}, "mock", FollowUpStatus.PENDING_REVIEW),
        ("Image quality retake", {}, "dark", FollowUpStatus.FOLLOW_UP_REQUIRED),
        ("Completed demo follow-up", {"swelling": True, "fever": True}, "none", FollowUpStatus.CLOSED)]
    added = 0
    for title, symptoms, image_kind, follow in scenarios:
        key = uuid5(NAMESPACE_URL, "clinsure/phase6/demo/" + title)
        try:
            get_case(key)
            continue
        except StoreError as exc:
            if exc.code != "CASE_NOT_FOUND":
                raise
        request = ScreeningRequest(patient_id="fictional-seed", age_range="18-64",
            symptoms=Symptoms(description="Fictional engineering scenario", duration_days=1,
                **{**dict.fromkeys(SIGNAL_CODES, False), **symptoms}))
        if image_kind == "dark":
            buffer = BytesIO()
            Image.new("RGB", (512, 512), (8, 8, 8)).save(buffer, format="PNG")
            result = receive_screening(request, buffer.getvalue(), "image/png")
        elif image_kind == "mock":
            # Synthetic pixels and explicit fake adapter-shaped signal, no external calls.
            image = Image.new("RGB", (512, 512))
            image.putdata([(70,70,70) if (x//16+y//16)%2 else (180,180,180) for y in range(512) for x in range(512)])
            buffer = BytesIO()
            image.save(buffer, format="PNG")
            quality = analyze_image(buffer.getvalue(), "image/png")
            model = ImageModelResult(model_name="clinsure-demo-fake", model_revision="demo", mode="mock",
                is_mock=True, top_prediction="DEMO_PATTERN_A", confidence=0.6,
                predictions=[Prediction(label="DEMO_PATTERN_A", score=0.6), Prediction(label="DEMO_PATTERN_B", score=0.4)],
                inference_success=True, reason_codes=["MODEL_MOCK"])
            q = triage(request)
            u = assess_uncertainty(model, image_requested=True)
            c = assess_compatibility(q, model, u, image_requested=True)
            decision = decide_referral(q, quality, model, u, c)
            result = ScreeningResult(case_id=key, status="completed", created_at=datetime.now(timezone.utc),
                image_quality=quality, model_outputs=model, model_confidence=model.confidence,
                uncertainty=u, contradiction=c, **decision.model_dump())
        else:
            result = receive_screening(request)
        result = result.model_copy(update={"case_id": key})
        try:
            save_result(result, is_seeded=True, scenario=title, follow_up_status=follow,
                note="Fictional workflow demonstration only. No clinician action occurred.")
            added += 1
        except StoreError as exc:
            if exc.code != "DUPLICATE_CASE_ID":
                raise
    return added
