"""Deterministic projection of actual pipeline results, never a second decision engine."""
from app.models.audit import AuditRecord, AuditReason, TimelineStep
from app.models.screening import ScreeningResult

DESCRIPTIONS = {
    "LOW_MODEL_CONFIDENCE": "Top model score is below the configured prototype engineering criterion.",
    "SMALL_TOP_SCORE_MARGIN": "Top two model scores are closer than the configured engineering margin.",
    "MODEL_DOMAIN_UNCERTAIN": "Image suitability for the skin-lesion research model is unverified.",
    "MODEL_DOMAIN_UNSUPPORTED": "The structured domain assessment reports unsupported input.",
    "COMPARISON_UNAVAILABLE": "No defensible implemented rule compares these signals.",
    "INSUFFICIENT_COMPARISON_INFORMATION": "Structured information is insufficient for comparison.",
    "MODEL_OUTPUT_INCOMPLETE": "Model output failed structural or distribution completeness checks.",
    "MODEL_OUTPUT_MISSING": "No output was available for requested image assessment.",
    "HUMAN_REVIEW_REQUIRED": "Deterministic safety logic requires professional review.",
    "QUESTIONNAIRE_PRIORITY_PRESERVED": "The final result retains questionnaire priority urgency.",
    "AI_SIGNAL_NOT_USED": "Model classes were not accepted as medical evidence.",
    "MODEL_MOCK": "Explicit fake demo output; no pretrained model inference.",
    "MODEL_SUCCESS": "The model adapter returned structured scores, not a diagnosis.",
    "MODEL_DISABLED": "Image model execution is disabled in server configuration.",
    "MODEL_UNAVAILABLE": "The model adapter could not provide inference.",
    "MODEL_TIMEOUT": "Model execution exceeded its configured time limit.",
    "INCOMPLETE_QUESTIONNAIRE": "Required structured questionnaire context is missing.",
    "NO_RULE_TRIGGERS": "No structured answer triggered a questionnaire rule; this does not establish safety.",
}


def build_audit(result: ScreeningResult) -> AuditRecord:
    s, q, m, u, c = result.safety, result.image_quality, result.model_outputs, result.uncertainty, result.contradiction
    retake = result.status == "image_retake_required"
    if result.status not in {"completed", "image_retake_required"}:
        raise ValueError("Only terminal pipeline results can be recorded")
    if not retake and (s is None or u is None or c is None):
        raise ValueError("Completed safety assessment missing")
    quality = "NOT_REQUESTED" if q is None else "PASSED" if q.usable else "FAILED"
    model = "SKIPPED_QUALITY_GATE" if q is not None and not q.usable else "NOT_REQUESTED" if q is None else "MISSING" if m is None else "MOCK" if m.is_mock else "SUCCESS" if m.inference_success else "FAILED"
    uncertainty = "SKIPPED_QUALITY_GATE" if retake else "NOT_APPLICABLE" if not u.assessed else "UNCERTAIN" if u.uncertain else "NO_FLAGS"
    comparison = c.status if c else "SKIPPED_QUALITY_GATE"
    sources = {
        "questionnaire": s.questionnaire_reason_codes if s else [],
        "image_quality": [x.value for x in q.issues] if q else [],
        "model": list(dict.fromkeys([*m.reason_codes, *([m.error] if m.error else [])])) if m else [],
        "uncertainty": u.reason_codes if u else [],
        "comparison": c.reason_codes if c else [],
        "safety": s.reason_codes if s else [],
        "final": result.reason_codes,
    }
    # Old snapshots are reconstructed for integrity checks, including the original wording.
    descriptions = DESCRIPTIONS
    if s and s.policy_version == "phase5-v1":
        descriptions = {**DESCRIPTIONS, "MODEL_DOMAIN_UNCERTAIN":
            "Image suitability for the dermoscopic research model is unverified."}
    reasons = [AuditReason(source=source, code=code, description=descriptions.get(code,
        f"Recorded {source.replace('_', ' ')} rule code: {code.replace('_', ' ').lower()}."))
        for source, codes in sources.items() for code in dict.fromkeys(codes)]
    def step(stage, status, source=None):
        return TimelineStep(stage=stage, status=status, reason_codes=sources.get(source, []))
    # Actual execution order: quality/model precede questionnaire triage in Phase 5.
    timeline = [step("Questionnaire received", "RECEIVED"), step("Image quality", quality, "image_quality"),
        step("AI model", model, "model"),
        step("Questionnaire triage", s.questionnaire_referral_level.value if s else "SKIPPED_QUALITY_GATE", "questionnaire"),
        step("Uncertainty", uncertainty, "uncertainty"), step("Compatibility", comparison, "comparison"),
        step("Human review", "NOT_ASSESSED" if retake else "REQUIRED" if result.human_review_required else "NOT_REQUIRED", "safety"),
        step("Final referral", result.referral_level.value if result.referral_level else "IMAGE_RETAKE_REQUIRED", "final")]
    voice = result.input_metadata
    if voice.input_method == "VOICE":
        if not voice.confirmed or voice.stt_status != "SUCCESS" or voice.extraction_status == "NOT_REQUESTED":
            raise ValueError("Voice result lacks confirmed processing metadata")
        timeline = [step("Speech transcription", "MOCK" if voice.is_mock else voice.stt_status),
                    step("Symptom extraction", voice.extraction_status),
                    step("User confirmation", "CONFIRMED")] + timeline
    return AuditRecord(case_id=result.case_id, timestamp=result.created_at,
        questionnaire_referral=s.questionnaire_referral_level if s else None,
        image_quality_status=quality, model_status=model, model_confidence=result.model_confidence,
        uncertainty_status=uncertainty, contradiction_status=comparison,
        final_referral=result.referral_level, human_review_required=result.human_review_required,
        reason_codes=list(dict.fromkeys(r.code for r in reasons)), reasons=reasons, timeline=timeline,
        result=result.model_copy(update={"persistence": None}, deep=True))
