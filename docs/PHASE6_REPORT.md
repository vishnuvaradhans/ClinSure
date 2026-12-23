# Phase 6 completion report

Phase 6 — Audit Trail, Follow-up Tracker & Polish. Completed 2026-09-21.

## 1. Files created

- `backend/app/models/audit.py`
- `backend/app/routes/cases.py`
- `backend/app/services/audit_service.py`
- `backend/app/services/case_store.py`
- `backend/app/services/demo_seed.py`
- `backend/app/services/recorded_screening.py`
- `backend/scripts/demo_database.py`
- `backend/tests/test_audit.py`
- `frontend/src/components/DemoMetrics.jsx`
- `frontend/src/pages/Cases.jsx`
- `frontend/src/pages/CaseDetails.jsx`
- `frontend/src/pages/cases.css`
- `frontend/src/services/cases.js`
- `frontend/src/services/cases.test.js`
- `docs/phase5-safety-baseline.json`
- `docs/examples/phase6-priority-audit.json`
- `docs/examples/phase6-closed-follow-up.json`
- `docs/PHASE6_REPORT.md`

## 2. Files modified

- `.gitignore`
- `README.md`
- `PROJECT_CONTEXT.md`
- `backend/.env.example`
- `backend/app/main.py`
- `backend/app/models/screening.py`
- `backend/app/routes/api.py`
- `backend/app/services/screening_stream.py`
- `backend/tests/conftest.py`
- `backend/tests/test_api.py`
- `frontend/index.html`
- `frontend/package.json`
- `frontend/src/components/ScreeningResult.jsx`
- `frontend/src/pages/Dashboard.jsx`
- `frontend/src/pages/Questionnaire.jsx`
- `frontend/src/services/api.js`

No new runtime dependencies. One earlier API field-set assertion was extended for `persistence`; earlier safety expectations were not relaxed. All tests use isolated temporary SQLite stores. Existing Phase 3-5 reports remain historical.

## 3. Final folder structure

```text
ClinSure/
|-- backend/
|   |-- app/
|   |   |-- config/
|   |   |   |-- __init__.py
|   |   |   |-- image_model.py
|   |   |   |-- image_quality.py
|   |   |   |-- safety.py
|   |   |   `-- settings.py
|   |   |-- models/
|   |   |   |-- __init__.py
|   |   |   |-- audit.py
|   |   |   |-- image_model.py
|   |   |   |-- image_quality.py
|   |   |   |-- referral.py
|   |   |   |-- safety.py
|   |   |   `-- screening.py
|   |   |-- routes/
|   |   |   |-- __init__.py
|   |   |   |-- api.py
|   |   |   `-- cases.py
|   |   |-- services/
|   |   |   |-- __init__.py
|   |   |   |-- audit_service.py
|   |   |   |-- case_store.py
|   |   |   |-- contradiction_detector.py
|   |   |   |-- demo_seed.py
|   |   |   |-- image_model.py
|   |   |   |-- image_quality.py
|   |   |   |-- local_model_worker.py
|   |   |   |-- recorded_screening.py
|   |   |   |-- referral_engine.py
|   |   |   |-- screening.py
|   |   |   |-- screening_input.py
|   |   |   |-- screening_stream.py
|   |   |   |-- triage_engine.py
|   |   |   `-- uncertainty_engine.py
|   |   |-- __init__.py
|   |   `-- main.py
|   |-- scripts/
|   |   |-- demo_database.py
|   |   `-- download_model.py
|   |-- tests/
|   |   |-- __init__.py
|   |   |-- conftest.py
|   |   |-- image_samples.py
|   |   |-- test_api.py
|   |   |-- test_audit.py
|   |   |-- test_image_api.py
|   |   |-- test_image_model.py
|   |   |-- test_image_quality.py
|   |   |-- test_safety.py
|   |   `-- test_triage.py
|   |-- .env.example
|   |-- requirements-dev.txt
|   |-- requirements-model.txt
|   `-- requirements.txt
|-- docs/
|   |-- examples/
|   |   |-- phase4-local-success.json
|   |   |-- phase4-missing-token.json
|   |   |-- phase5-live-local.json
|   |   |-- phase5-model-unavailable.json
|   |   |-- phase5-priority-low-score.json
|   |   |-- phase6-closed-follow-up.json
|   |   `-- phase6-priority-audit.json
|   |-- PHASE3_REPORT.md
|   |-- PHASE4_REPORT.md
|   |-- PHASE5_REPORT.md
|   |-- PHASE6_REPORT.md
|   `-- phase5-safety-baseline.json
|-- frontend/
|   |-- src/
|   |   |-- components/
|   |   |   |-- AIAnalysis.jsx
|   |   |   |-- DemoMetrics.jsx
|   |   |   |-- ImageQualityFeedback.jsx
|   |   |   |-- ImageUpload.jsx
|   |   |   |-- ModuleCard.jsx
|   |   |   |-- SafetyDetails.jsx
|   |   |   |-- ScreeningResult.jsx
|   |   |   `-- SystemStatus.jsx
|   |   |-- pages/
|   |   |   |-- CaseDetails.jsx
|   |   |   |-- Cases.jsx
|   |   |   |-- Dashboard.jsx
|   |   |   |-- Questionnaire.jsx
|   |   |   |-- cases.css
|   |   |   `-- questionnaire.css
|   |   |-- services/
|   |   |   |-- api.js
|   |   |   |-- api.test.js
|   |   |   |-- cases.js
|   |   |   |-- cases.test.js
|   |   |   `-- safetyContract.js
|   |   |-- App.jsx
|   |   |-- main.jsx
|   |   `-- styles.css
|   |-- .env.example
|   |-- index.html
|   |-- package-lock.json
|   |-- package.json
|   `-- vite.config.js
|-- .gitignore
|-- PROJECT_CONTEXT.md
`-- README.md
```

Generated dependencies, builds, logs, private environment files, fixture images, caches and runtime database/backups are omitted. Runtime store: `backend/data/clinsure-demo.sqlite3` (ignored).

## 4. Database schema

SQLite uses three tables:

| Table | Fields and constraints |
| --- | --- |
| screening_cases | case_id TEXT PK, created_at TEXT, nullable referral_level TEXT, human_review_required INTEGER 0/1, status TEXT, is_seeded INTEGER 0/1, scenario TEXT |
| audit_records | case_id TEXT PK/FK to screening_cases, payload TEXT containing validated schema-version-1 JSON |
| follow_ups | case_id TEXT PK/FK, follow_up_status checked enum, note TEXT <=500 chars, updated_at TEXT, revision INTEGER >=1 |

Case, audit and initial follow-up are inserted in one transaction. Foreign keys are enabled per connection. UPDATE/DELETE triggers protect original cases and audits. Only follow-up status, note, timestamp and revision can change through the API. Repeated IDs return a conflict and cannot overwrite prior decisions. Concurrent editors must send the current revision; stale updates return 409.

Default path is based on the backend source directory. `CLINSURE_DB_PATH` overrides it; `CLINSURE_SEED_DEMO=true` seeds on startup. No PostgreSQL, Redis or cloud infrastructure was added. `python -m scripts.demo_database` initializes/reseeds; after stopping the server, `python -m scripts.demo_database --reset --confirm-demo-reset` archives the old file and creates a fresh seeded store. Backups are preserved, not deleted.

## 5. Audit-record structure

`AuditRecord` contains schema_version, case_id, timestamp, questionnaire_referral, image_quality_status, model_status, model_confidence, uncertainty_status, contradiction_status, final_referral, human_review_required, the union of reason_codes, source-specific reasons with technical descriptions, ordered timeline steps and the full original typed ScreeningResult snapshot. Nested safety metadata retains policy version, baseline reasons/flag, review triggers, urgency preservation and evidence-use status.

Source groups cover questionnaire, image quality, model (including errors), uncertainty, comparison, safety and final reasons. Descriptions use a deterministic technical lookup with a neutral source/code fallback. No LLM or generated clinical note exists. The snapshot excludes raw questionnaire input; the persistence delivery field is null inside the stored decision.

The timeline follows actual existing execution order, not an idealized mock sequence. It starts with received questionnaire, then quality/model before questionnaire triage, uncertainty, comparison, review and final result. No-image stages are explicitly not requested/applicable. Retakes preserve the early gate and mark later stages skipped, questionnaire referral null, and human review not assessed. No new inference runs to fill a missing audit.

## 6. Follow-up statuses

Canonical Python enum: PENDING_REVIEW, REVIEWED, REFERRED, FOLLOW_UP_REQUIRED, CLOSED. Manual notes are bounded to 500 characters. New submitted cases start PENDING_REVIEW regardless of referral; this is a demo administrative label, never medical escalation. Seeded retake starts FOLLOW_UP_REQUIRED and the completed example starts CLOSED. Any status can transition to another for demonstration. No transition provides treatment advice or changes the original human-review flag.

## 7. New API endpoints

| Endpoint | Behavior |
| --- | --- |
| GET /api/cases | Case/follow-up collection with filters and pagination |
| GET /api/cases/{UUID} | Original summary plus latest follow-up |
| GET /api/cases/{UUID}/audit | Original immutable audit snapshot |
| GET /api/follow-ups | Same filtered collection, focused on follow-up |
| PATCH /api/follow-ups/{UUID} | Validated status/note/revision update |
| GET /api/demo-metrics | Total, original priority/human-review, pending follow-up counts |

Filters: referral_level, human_review_required, follow_up_status. Pagination limit 1-100 (default 50), offset >=0. Unknown case/audit: 404; invalid data: 422; duplicate ID/stale revision: 409; inaccessible or invalid database/stored record: safe 503. SQLite paths, SQL errors and credentials are never returned. Local CORS origins are preserved with PATCH added. API responses use no-store caching.

Existing JSON/multipart screening and NDJSON progress remain. A post-decision wrapper appends `persistence: saved|unavailable`. If storage is down, the computed referral is still returned and the UI states it was not saved. No automatic persistence retry, inferred audit or replacement referral is produced. Invalid requests do not create records.

## 8. UI pages/components

- `/#/cases`: mobile-friendly case cards, seeded/submitted fictional labels, referral/human-review/follow-up filters, pagination, empty/loading/error/retry states.
- `/#/cases/{UUID}`: original predefined referral and visible human review, collapsed existing safety/model details, additional developer audit timeline/source reasons, separate mock follow-up editor with saved timestamp/revision handling.
- Dashboard: clearly labeled prototype metrics, tracker navigation, Phase 6 milestone, refresh after completed submission.
- Screening: conditional static flow guide, preserved real quality/model progress, saved-audit link or explicit storage failure. No fake loading timers or unexecuted safety stages.

Model scores and labels remain inside developer disclosures. Human-review warnings stay prominent. Priority retains its urgent message and the instruction not to wait when human review is required. Closing a follow-up never hides or downgrades the original priority result.

## 9. Example audit trail

Live browser-submitted fictional case: `baae9ad3-2462-4243-8e99-2aa6739e6209`.

```text
Questionnaire received: RECEIVED
Image quality: NOT_REQUESTED
AI model: NOT_REQUESTED
Questionnaire triage: PRIORITY_REVIEW [BLEEDING_PRESENT]
Uncertainty: NOT_APPLICABLE
Compatibility: NOT_APPLICABLE
Human review: NOT_REQUIRED
Final referral: PRIORITY_REVIEW [BLEEDING_PRESENT]
```

The no-image case does not fabricate a separate uncertainty-triggered human review: the urgent referral itself remains active. Its fixed message is “Prompt medical evaluation is recommended.” Full [actual audit response](examples/phase6-priority-audit.json).

The uncertain seeded image case uses explicitly fake .60/.40 demo scores, resulting in MODEL_MOCK, LOW_MODEL_CONFIDENCE, MODEL_DOMAIN_UNCERTAIN and COMPARISON_UNAVAILABLE. Existing rules yield HUMAN_REVIEW. It never pretends a pretrained model ran on a patient image.

## 10. Example follow-up case

The live priority case was changed to CLOSED with the manually entered fictional note: “Fictional demo closed; original priority referral is retained. No real care occurred.” Its revision increased to 2 while the original PRIORITY_REVIEW and audit stayed unchanged. Full [actual case/follow-up response](examples/phase6-closed-follow-up.json).

The five seeds are routine referral, priority referral, uncertain fake image signal, image-quality retake, and closed clinical-review follow-up. Stable IDs make seeding idempotent and preserve edits. All are explicitly DEMO / FICTIONAL DATA. Submitted data is also demo-only, differentiated by is_seeded=false.

## 11. Verification

Before changes: **171 backend / 27 frontend tests passed**. After Phase 6: **198 backend / 40 frontend tests passed**; production Vite build passed. Two existing upstream TestClient deprecation warnings remain. External inference is mocked in automated tests.

Added backend coverage: completed audit, exact final result, reason-code sources, human-review state, follow-up creation/all statuses, original audit byte-for-byte preservation, stale revision, invalid fields/statuses/notes, unknown case, seed identity/idempotence, quality-skipped timeline, raw-image/identifier/description/token omission, duplicate prevention, SQL immutability triggers, database failure/corruption, missing/malformed/inconsistent audit, filtering/pagination, NDJSON persistence, original referral-field preservation and PATCH CORS.

Added frontend service coverage: collection filters, detail validation, PATCH payload/revision, safe 404/409/503 feedback, malformed data/provenance, mismatched follow-up IDs, changed audit referrals, demo metrics and offline errors. Existing screening stream, safety contract and model tests pass.

Live browser checks: five seeded cards, human-review filter, unchanged original decision after follow-up save, collapsed technical sections, expanded real backend timeline, new priority submission with saved link and counters, priority retained after CLOSED, and desktop/mobile layouts. Expanded audit at 390px: document width and scroll width both 375px (scrollbar excluded), no horizontal overflow. Preview uses local inference enabled; seeding itself makes no external calls.

## 12. Known limitations

This is prototype auditability, not production healthcare compliance. No HIPAA, ABDM, CDSCO or other certification is claimed. No authentication, clinician identities, EHR integration, real notifications, encryption-at-rest, retention automation or real care workflow exists. Local file owners can alter the database; triggers do not constitute a tamper-proof ledger. The audit is immutable but follow-up edit history is not retained, only its latest state/revision. Audit schema version 1 is supported; no production migration framework is provided.

No raw image, submitted patient ID, age, description, filename or API token is persisted. Decision-derived symptom codes and model metadata are retained; real inputs would therefore still produce sensitive data. Manual notes are not automatically scrubbed. Use fictional data only. Database failure means no saved case for that attempt, clearly disclosed; it never changes the computed referral. A retake still has no medical referral and no inferred questionnaire urgency. Pre-existing unvalidated thresholds/domain limitations remain.

## 13. Phase 5 safety unchanged

**AI cannot make a final referral less urgent than the questionnaire baseline.** The entire previous suite, including the 115-combination invariant, passes. Pre-change SHA256 fingerprints in `phase5-safety-baseline.json` match all eight protected files: the screening orchestrator, triage engine, uncertainty engine, compatibility detector, referral engine, image quality/model services and safety configuration. No medical rule, cutoff, priority ordering, model, predefined backend message or domain policy changed. The result schema only gained delivery/persistence metadata; storage and follow-up cannot mutate the decision.

## 14. Stopping point

**Phase 7 has not started.** No speech-to-text, Whisper, voice collection, TTS, telephone/IVR/Twilio, clinician accounts, production authentication, hospital integration, new medical intelligence, diagnosis or treatment was added. Work stops after Phase 6.
