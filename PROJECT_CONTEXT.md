## Current skin-only intake (skin-v1)

This section supersedes the historical intake descriptions below. The patient form uses one six-item definition in frontend/src/services/questionnaire.js for tap controls, spoken prompts, extraction validation and review. Both paths submit questionnaire="skin-v1", confirmed=true and symptoms through SkinRequest. SkinAnswers defines body_area (face/trunk/arms/legs/other), duration (under_week/weeks/months/over_three) and nullable strict booleans changed, bleeding_or_nonhealing, inflammation and fever_or_severe_pain. SkinSymptoms adds a nullable note capped at 500 characters. No intake ID, age or exact onset is needed. The server creates the case UUID. Missing and unsure values remain null.

The voice extraction endpoint accepts the same questionnaire marker. Isolated statements may populate individual groups. A denial of one symptom cannot negate its whole group. Voice confirmation binds the reviewed fields and note to the proof. Typed confirmation is also required. The immutable audit keeps input method, confirmation and decision metadata without storing the note or transcript. Existing unversioned screening and voice clients retain their legacy validation and mappings. Original audits and the independent follow-up table require no rewrite.

The following deterministic mappings are demonstration choices without clinical validation. A positive fever/severe pain group overrides missing fields and image scores. The combined bleeding/oozing/crusting/non-healing group also preserves priority because it cannot exclude bleeding, which may over-refer. Change or inflammation leads to clinical review. Incomplete answers flag human review while preserving higher urgency. Duration of at least one week alone leads to routine review. A complete negative set under one week retains the self-care template. No free text or model output selects a referral.

OpenCV still blocks inference for failed quality. A confirmed priority skin answer can complete with a quality failure, IMAGE_RETAKE_REQUIRED and human review. The audit records SKIPPED_QUALITY_GATE for inference. Other quality failures retain terminal retake. Corrupt or unsupported uploads still return validation errors. Remove an invalid upload to submit answers alone. Keep backend and frontend deployed together for the new response variant.

## Current migration

[SkinTag SigLIP v1 migration](docs/SKINTAG_MIGRATION.md) supersedes historical image-model, questionnaire, timeout and test details below. The shared form now accepts explicit Unknown and includes a review step. The deterministic triage and referral functions retain their existing rules. The new policy identifier distinguishes image metadata for immutable audit reconstruction.

# Project

ClinSure

## Core Principle

AI provides signals. A deterministic rules engine makes the final referral decision. Uncertain or contradictory cases must eventually escalate to human review. ClinSure never provides a diagnosis.

## Current Status

**PHASE 8 COMPLETE — HACKATHON PROTOTYPE COMPLETE**

Final verification: 244 backend tests, 59 frontend tests, production build, pip dependency check and eight protected safety hashes passed. Real local image inference, synthetic AudioWorklet-to-Whisper voice with correction/confirmation, typed screening, bad-image gate, audit/follow-up and browser read-aloud were exercised. Representative phone (390), tablet (768) and desktop (1280) layouts were inspected. No clinical or physical-microphone validation is claimed.

## Implemented

1. Phase 1 — Foundation, contracts, React/FastAPI and health checks.
2. Phase 2 — Structured questionnaire and deterministic baseline triage.
3. Phase 3 — Bounded image uploads and terminal quality gate.
4. Phase 4 — Configured pretrained image signals, local/hosted/explicit mock adapters.
5. Phase 5 — Uncertainty, unavailable-compatibility handling and non-downgrade final referral.
6. Phase 6 — Minimal immutable audit and independent mock follow-up tracker.
7. Phase 7 — Reviewed voice accessibility and exact-message read-aloud.
8. Phase 8 — Integrated progress, responsive polish, recording playback/signal feedback, compound-negation fix, reproducible demo preparation, safe reset checks and final handoff.

See [final project report](docs/FINAL_PROJECT_REPORT.md), [demo guide](docs/DEMO_GUIDE.md), [judge FAQ](docs/JUDGE_FAQ.md) and [README](README.md). Phase 8 ends the hackathon scope; there is no Phase 9.

## Detailed Implemented Features

* Phase 7 browser AudioWorklet recording, explicit upload, 30-second/960,044-byte WAV limits, microphone cleanup and typed fallback
* Local pinned Whisper tiny adapter, dedicated offline worker, explicit model download, visible mock/disabled modes and bounded inference timeout
* Editable transcript and conservative schema-validated lexical extraction; unmentioned/unclear answers remain nullable UNKNOWN
* Mandatory review and backend confirmation proof bound to the exact shared questionnaire; no separate voice referral rules
* Exact-message browser TTS with explicit play/pause/resume/stop/replay; written results survive TTS failure
* Voice processing/correction/mock metadata in immutable case audit and metadata-only STT success/failure attempts; no audio or transcript persistence
* Frontend dark mode preserved and extended to voice controls


* Phase 1 React/Vite dashboard, FastAPI backend, health endpoints, REST service layer, and explicit local CORS preserved
* Shared screening/result schema extended without removing fields or referral enum values
* Structured symptom questionnaire and responsive frontend form
* Pydantic questionnaire validation with strict booleans, bounded age and strings, and integer duration
* Deterministic triage engine with explicit highest-risk-first priority
* Referral categories, machine-readable reason codes, fixed patient-facing messages
* Patient-facing referral result, readable reasons, safety notice, edit/reset controls
* Loading, validation, backend unavailable, unexpected-error states, and duplicate submission protection
* Backend tests for rule scenarios, validation, legacy contracts, precedence, UTC/UUID, health and CORS

* Optional image upload, filename, preview, change/remove controls
* JSON and multipart FastAPI handling on the existing screening endpoint
* OpenCV/NumPy integration and bounded decode/integrity validation
* Blur, brightness, contrast, resolution checks and typed image-quality reason codes
* Centralized configurable engineering thresholds and upload/pixel limits
* Terminal image-quality gate with fixed retake response and null model fields
* Frontend quality feedback with optional developer metrics
* Synthetic automated image-quality tests and multipart API regression tests

* Pretrained skin-lesion model integration with pinned checkpoint and preprocessing
* Replaceable local Transformers, Hugging Face endpoint and explicit mock adapters
* Server-only environment configuration, offline local worker and explicit weight-download script
* Typed structured model output, multiple scores, top-score capture and model reason codes
* Disabled/missing-token/unavailable/timeout/malformed/error handling that preserves questionnaire referrals
* Backend-driven image-quality and AI progress; neutral AI card with collapsed developer labels
* Automated model-service, gate, referral independence and streaming tests

* Dedicated uncertainty engine and validated centralized engineering thresholds
* Top-score, top-two margin, completeness/failure/mock and model/domain reliability handling
* Conservative compatibility framework that reports unavailable comparisons without invented medical mappings
* Unified deterministic final referral engine and fixed messages
* Human-review escalation with priority/clinical/routine urgency preserved
* Explicit runtime and test non-downgrade invariant
* Unified reason codes and typed uncertainty/contradiction/safety metadata
* Frontend final referral, human-review notice and collapsed technical decision path
* Phase 5 service, API, invariant and frontend contract tests

* Persistent minimal SQLite demo case records
* Structured immutable audit snapshots and backend decision timelines
* Separate mock follow-up status/notes with optimistic revisions
* Seeded fictional cases, case tracker and case details views
* Labeled demo dashboard counts and screening workflow guide
* Patient/developer separation and explicit storage-failure handling
* Phase 6 persistence, API, immutability, privacy and UI-service tests

## Future Production Work

* production clinical thresholds
* clinically validated contradiction rules
* reliable automatic model-domain detection
* prospective clinical validation
* human review queue or clinician notification
* doctor dashboard
* production IVR integration
* live phone number
* telephony deployment
* real hospital/EHR integration
* real clinician accounts
* production authentication
* production healthcare database
* production privacy/compliance certification

## Completed Phase History

1. Phase 1 — Foundation & Contracts
2. Phase 2 — Questionnaire + Basic Triage
3. Phase 3 — Image Quality Checker
4. Phase 4 — Dermoscopic skin-lesion AI signal adapter
5. Phase 5 — Uncertainty + Contradiction + Unified Referral Engine
6. Phase 6 — Audit Trail + Follow-up Tracker + Polish
7. Phase 7 — Browser Voice Accessibility; real phone/IVR deployment remains future work
8. Phase 8 — Final Integration, Testing, Polish and Demo Readiness (complete)

## Architecture Decisions

* Existing folders, routes and frontend API service are retained. Models in `backend/app/models/screening.py` remain canonical and exposed through OpenAPI.
* `services/triage_engine.py` preserves questionnaire baseline rules. `services/referral_engine.py` now exclusively selects the final referral and fixed message using structured safety inputs. `services/screening.py` orchestrates them and adds UUID4/UTC timestamps. Routes and React contain no referral rules.
* Priority: bleeding/numbness → PRIORITY_REVIEW; incomplete questionnaire → HUMAN_REVIEW; worsening or multiple concerning signals → CLINICAL_REVIEW; other signals or persistence → ROUTINE_REVIEW; otherwise SELF_CARE. README documents every rule.
* Seven-day persistence and two-signal counting are unvalidated hackathon constants. Any bleeding is conservatively escalated; its severity is not inferred. These rules must not be used as real medical guidance without professional review.
* All positive structured signals are returned as reason codes. Duration and completeness add codes. Free text is not interpreted. Age/age range is context only; there is no demographic-specific triage.
* New boolean answers default to None for old-client compatibility, never False. Missing answers/age route to human review unless a known priority flag overrides; `human_review_required` remains true in that case. This remains questionnaire completeness checking; Phase 5 adds independent image uncertainty/compatibility checks.
* Existing minimal Phase 1 JSON remains accepted, but now produces a completed HUMAN_REVIEW result. `received` remains in the enum for compatibility. No shared response fields were removed.
* API accepts exact age or age range. UI requires range and explicit Yes/No for every question. Invalid supplied values produce 422. If both age and range are supplied they are not cross-checked; neither affects rules.
* Phase 6 persists minimal fictional decision summaries and separate mock follow-ups, without raw questionnaire input, images or credentials. No production authentication. Phase 4 adds optional image classification after quality approval. Local mode runs offline; explicitly configured hosted mode sends normalized images to its endpoint. UUID case IDs differ from submitted patient IDs. Refresh clears frontend state. App code does not log questionnaire content.
* Frontend errors retain input; result headings receive focus. Editing removes stale results and new-case reset clears answers. The remaining phone/IVR module card is informational; no human review queue exists.
* CORS stays limited to localhost/127.0.0.1:5173 with no credentials. Health indicates reachability only. Existing project version 0.1.0 is retained.

## Phase 1 Verification — 2026-09-18

* Backend starts successfully under Uvicorn; live POST returns the shared receipt contract.
* All 13 backend tests passed, including invalid-request rejection and no clinical output.
* Vite development server starts and the production build succeeds.
* Browser confirmed Connected → Disconnected (backend stopped) → Connected (backend restarted), using Refresh.
* Desktop and 390px mobile layouts were visually inspected; all six planned modules remain informational.
* README setup and API instructions match the installed and tested project. No Phase 2 work was implemented.
* Two upstream test-client deprecation warnings were emitted; tests passed without failures.

## Phase 2 Verification — 2026-09-19

* 39 backend tests passed, including all requested triage scenarios, strict validation, persistence boundary, legacy missing-data handling, contract shape, UUID/UTC, health, and CORS. One test exhaustively checks that bleeding wins over all 1,024 combinations of the remaining boolean symptoms.
* 8 frontend service tests passed: health, submission, 422 errors, offline errors, HTTP 500, invalid JSON, legacy response rejection, and timeout feedback.
* Production Vite build passed. Existing two upstream backend test-client deprecation warnings remain.
* Live browser: required-field validation prevented empty submission; fictional swelling+fever returned Clinical Review; adding bleeding returned Priority Review with all reasons.
* Browser verified edit preserves answers, new case resets every answer, offline submission retains input and shows error, and retry after backend restart returns a result.
* Desktop result and 390px mobile form/result visually inspected. Both local servers run successfully and the dashboard health check is connected.
* No diagnosis, AI, images, uncertainty scoring, contradiction detection, or Phase 3+ implementation added. Rules remain unvalidated prototype logic.

## Phase 3 Architecture Decisions

* `POST /api/screening` supports both the unchanged JSON request and multipart with `questionnaire` JSON text + `image`. OpenAPI exposes both, with Pydantic-derived JSON schema.
* `services/screening_input.py` owns transport parsing, `services/image_quality.py` owns file validation/quality, and the existing `services/triage_engine.py` is unchanged. `services/screening.py` owns the quality gate and result envelope. Routes contain no thresholds or triage rules.
* The previously nullable `image_quality` slot now uses `ImageQualityResult`; `image_retake_required` extends the status enum. Every prior response field remains. No-image results are unchanged.
* Quality failure returns before downstream triage, with null referral, false human-review flag, quality reasons, and no confidence/model output. This is a request to retake, not a medical assessment; UI explains questionnaire-only fallback. Future model code belongs only after the early return. No fake model stage was added.
* All thresholds/limits live in `config/image_quality.py`; current values are 5 MiB upload, 12 MP/6,000px maximum decode, 256px minimum sides, Laplacian variance >=100, brightness 40–215, contrast >=20, and 1,024px maximum analysis side. They are prototype engineering choices, not clinically validated cutoffs.
* MIME and actual format must agree. Pillow validates integrity/dimensions before OpenCV decode; NumPy calculates statistics. Headless OpenCV avoids GUI dependencies. Alpha composites onto white and 16-bit data normalizes to 8-bit.
* Starlette 1.6 body limiter caps total bytes even for chunked requests; parser restricts one file and one text field. Uploaded filenames never become paths. Temporary parser spools close after use; no permanent image storage or external image transmission.
* Frontend keeps the optional File only in React state, revokes preview URLs on cleanup, sends FormData without manually setting Content-Type, validates retake responses separately, and keeps questionnaire-only JSON behavior.

## Phase 3 Verification — 2026-09-19

* 74 backend tests passed, including all existing Phase 1/2 tests. Synthetic fixtures cover pass/fail metrics, truncated/unsupported/mismatched files, transparency, dimension/upload/body limits, request validation, and quality-gate early return.
* 16 frontend API tests passed; production Vite build passed. Two existing upstream test-client deprecation warnings remain.
* Live browser verified PNG/JPEG previews and passes, dark-image retake, readable issue messages, change/remove, corrupted-preview rejection, retained answers, and questionnaire-only fallback.
* Mobile form/result layout checked at 390px. Both local servers run successfully.
* README and Phase 3 report document thresholds, limits, API formats, full responses, file changes, and setup/test commands.
* No Phase 4+ implementation: no classifier, inference, medical image meaning, confidence, uncertainty score, contradiction detection, multimodal fusion, voice or doctor dashboard.

## Phase 4 Architecture Decisions

* Exact checkpoint: `gianlab/swin-tiny-patch4-window7-224-finetuned-skin-cancer`, revision `3b408dc64c66e7a39c86b87d2283146821a8be28`. Seven-class HAM10000-derived dermoscopic lesion classifier, not a general wound model. No clinical validation or accuracy claim; smartphone domain suitability is unverified.
* `services/image_model.py` contains the adapter protocol, local/hosted/mock implementations, strict output validation and safe error mapping. Routes contain no model vendor logic. `models/image_model.py` supplies the typed shared response slot.
* Quality early return is retained before any classifier invocation. No-image requests retain null model fields. Quality-approved requests get a separate success/failure signal; model codes never enter questionnaire referral reasons. `triage_engine.py` is unchanged.
* Feature defaults disabled. Server variables configure enable flag, mode, ID, revision, endpoint, token, timeout and retries. `.env.example` documents shell loading; secrets never go to frontend. Mock is opt-in and conspicuously fake, with non-medical demo labels and no silent fallback.
* Local optional requirements use Torch 2.10.0 and Transformers 4.57.6. An explicit download script caches only model files. Per-request offline CPU subprocess reads image via stdin, loads weights with `weights_only=True` and no remote code, returns scores via stdout, and is killed/reaped on timeout. No uploaded images are saved by inference.
* Hosted adapter sends metadata-stripped PNG bytes only, no questionnaire, with HTTPS and no redirects/proxy inheritance. It bounds response size, validates known labels/scores, and maps vendor errors without exposing content. A deployed compatible endpoint is required; this checkpoint has no shared Inference Provider deployment. Hosted path is mock-tested, not live-certified.
* `Accept: application/x-ndjson` opts into progress on the same endpoint. Default JSON is preserved. `screening_stream.py` wraps the same service; frontend shows real quality stages before real/model-demo stages, never fabricated timers. Invalid stream/response does not become a referral.
* Neutral AI card has a visible non-diagnosis disclaimer. Medical labels and model identifiers remain in collapsed developer details. Confidence is an uninterpreted model output score. No Phase 5 fusion, uncertainty, contradiction, escalation or queue is implemented.

## Phase 4 Verification - 2026-09-20

* 117 backend tests passed, preserving all earlier phase scenarios. Model tests cover actual quality gating, sorted structured scores, low-score referral independence, HTTP errors, token/configuration/disabled cases, bounded retries, local timeouts, unsupported inputs, malformed/nonfinite/oversized outputs and streaming order.
* 23 frontend service tests passed; Vite production build and Python dependency check passed. Two existing upstream test-client deprecation warnings remain.
* Real pinned pretrained weights ran locally on synthetic checkerboard fixtures, returning all seven scores with top output 0.6541870832443237. This is an execution check, not clinical validation; no patient images were used. Hosted endpoint behavior is mocked in automated tests, with no live paid endpoint provisioned.
* Live browser verified checking quality then model analysis, neutral success card, initially hidden class labels, expanded developer details, unchanged questionnaire referral, dark-image retake with no model card, retained answers, explicit fake-demo badge, missing-token failure with referral preserved, and 390px responsive layout without horizontal overflow.
* README, backend environment template and Phase 4 report document real/local/mock setup, exact checkpoint/revision, input/output, full example responses and limitations. Optional model dependencies and public weights were installed/cached in this workspace.
* No Phase 5+ work implemented. AI does not alter questionnaire referral logic.

## Phase 5 Architecture Decisions

* Preserve the Phase 1-4 services and requests. Existing questionnaire rules, image checks, pretrained adapters, JSON/multipart parsing, progress streaming, CORS and version remain. `ReferralLevel` moved to `models/referral.py` to avoid schema cycles and remains importable from `models/screening.py`.
* `config/safety.py` centralizes immutable validated engineering thresholds: top score 0.80, top-two margin 0.20, full-distribution sum tolerance 0.01. These are not clinically validated and model confidence is not disease probability. No entropy added.
* `uncertainty_engine.py` separately checks missing/failed output, malformed/incomplete/full-class distributions, top-field consistency, scores/margins, mocks, configured checkpoint identity and unverified domain. Numeric checks use unrounded values; a 1e-12 equality tolerance is arithmetic only.
* No domain detector or trusted image acquisition metadata exists. All quality-approved uploads are UNVERIFIED and carry MODEL_DOMAIN_UNCERTAIN even at high scores. A technical unsupported-input error does not prove anatomical domain mismatch. No public request field can override this guard.
* Every usable uploaded image requests model assessment; therefore unavailable/disabled/mock models and unverified domain trigger human review. Questionnaire-only submissions do not require a model and preserve their previous referral, message, flag and reason list. Missing optional images are not failures.
* `contradiction_detector.py` returns COMPARISON_UNAVAILABLE for current image cases, with supporting reasons; no-image comparison is NOT_APPLICABLE. No class/symptom clinical mappings or claimed contradictions exist. Future rule-backed conflict types are supported structurally and tested only with clearly synthetic rule IDs.
* `referral_engine.py` is the single final-decision authority. SELF_CARE plus caution becomes HUMAN_REVIEW; ROUTINE/CLINICAL/PRIORITY remain with added human-review flags. Priority keeps its urgent fixed message. The human-review flag never replaces urgency. Questionnaire incompleteness remains active.
* Runtime/test invariant: final severity >= baseline severity. Engineering comparison ranks SELF=0, HUMAN=ROUTINE=1, CLINICAL=2, PRIORITY=3. Human review is a workflow flag, not an urgent tier. The existing retake state has no final referral and stays outside that invariant.
* Completed responses add typed uncertainty, contradiction and safety objects. Model slots are preserved. Baseline questionnaire reasons are recorded independently; final image reasons merge safety codes without duplicates. Class labels never become patient-facing advice.
* Quality failure still returns before triage/model/safety processing with null referral/model/safety fields and existing retake messaging. This is a retake request, never reassurance about symptom urgency.
* Frontend shows final referral and human review first, including explicit priority dominance and no clinician-contact claim. Scores, domain/compatibility status, margin, reason codes and decision path remain in collapsed developer/demo details. Mock label and non-diagnosis disclaimer stay visible. Completed responses from stale Phase 4 backends are rejected as incomplete safety contracts.
* No Phase 6/7 work, clinical validation, diagnosis, treatment, queue, audit persistence, follow-up or voice functionality is added.

## Phase 5 Verification - 2026-09-21

* Baseline before changes: 117 backend and 23 frontend tests passed. Final: 171 backend and 27 frontend tests passed; production Vite build and Python dependency check passed. Two existing upstream TestClient warnings remain.
* Added safety tests cover all requested cases, input-override rejection and the non-downgrade invariant across 115 combinations of all five questionnaire levels and 23 model scenarios. Unit tests mock external inference.
* Actual local inference on a synthetic checkerboard preserved priority and added human review. Live UI verified urgent-message dominance, model-disabled fallback, questionnaire-only fallback, collapsed/expanded safety details and desktop/390px mobile layout without horizontal overflow. Local model enablement restored after failure testing.
* README and docs/PHASE5_REPORT.md document configuration, conservative domain/comparison limitations, reason codes, file manifest/tree, rules, examples and verification. Two controlled examples are explicitly distinguished from one real local inference example.
* Phase 5 complete. No Phase 6/7, clinical validation, audit UI, follow-up tracker, clinician queue, speech-to-text, voice, TTS or IVR implemented.

## Phase 6 Architecture and Verification - 2026-09-21

* `recorded_screening.py` wraps the unchanged Phase 5 service after it computes its result. Both JSON and NDJSON routes use it. It never changes a medical-facing field; persistence is saved/unavailable, explicitly shown by the UI. Database outages do not hide computed referrals. Invalid submissions are not saved; terminal quality retakes are recorded with downstream stages skipped.
* `audit_service.py` projects actual structured outputs, grouped reason codes/descriptions and a logical execution-order timeline. No LLM, new medical rules or invented stages are used. Raw patient IDs, descriptions, age, filenames, images and tokens are not persisted.
* `case_store.py` uses built-in SQLite and three transactionally inserted entities. Screening/audit UPDATE/DELETE triggers enforce application-level immutability; separate follow-up status/note edits use optimistic revisions. Stored JSON is validated and checked against case metadata. Missing/corrupt data gets explicit errors rather than reconstruction. This is not tamper-proof or compliance-certified storage.
* Default database backend/data/clinsure-demo.sqlite3; CLINSURE_DB_PATH overrides it. CLINSURE_SEED_DEMO=true seeds five deterministic fictional scenarios idempotently. Reset CLI archives the old configured database; stop server before using it. No automatic overwrite of seeded follow-up edits.
* New collection/detail/audit/follow-up/metrics API endpoints use Pydantic validation, safe errors, local CORS plus PATCH and no-store caching. The frontend adds /#/cases and /#/cases/{UUID}, three filters, pagination, separate mock follow-up editor, collapsed developer audit, visible human review and labeled demo counters.
* Baseline before changes: 171 backend and 27 frontend tests. Phase 6: 198 backend and 40 frontend tests, production build passed. Existing two TestClient deprecation warnings remain. Phase 5 non-downgrade tests pass; eight core safety/config files retain their pre-change SHA256 hashes recorded in docs/phase5-safety-baseline.json.
* Live UI verified seeded cases, human-review filtering, expanded actual audit, successful mock status/note updates, submitted priority case -> saved audit link, priority retained after closing follow-up, updated dashboard counts, and responsive desktop/390px layout without horizontal overflow.
* Prototype auditability only: no real clinician, authentication, hospital integration, production privacy certification, clinical validation, diagnosis or treatment. At the Phase 6 handoff, Phase 7 had not started. This historical status is superseded by the Phase 7 section below.

## Appearance update - 2026-09-22

* Added accessible header light/dark toggle, system-preference initial theme, and localStorage appearance-only persistence. Theme initializes before paint and works without storage access. Dark palette covers dashboard, forms, tracker, audits, review/priority warnings and error states. No backend or safety behavior changed. Production frontend build passed; browser verified toggling, reload persistence and narrow-screen form readability.


## Phase 7 architecture and verification — 2026-09-22

* Voice wraps the existing screening route; core Phase 5 quality/model/triage/uncertainty/compatibility/referral/config files remain unchanged. The persistence wrapper verifies confirmation before calling that service, then attaches voice metadata after its decision.
* STT defaults to local cached `openai/whisper-tiny`, revision `169d4a4341b33bc18d8881c4b69c2e104e1cc0af`, CPU subprocess with 90-second deadline and no audio files or external transcription. `STT_MODE=mock` is visibly fake; no silent fallback. `SYMPTOM_EXTRACTION_MODE=rules`, `TTS_MODE=browser|mock|disabled` have explicit failure handling.
* Candidate fields require strict nullable values. Conservative isolated-clause English and limited Romanized Hinglish matching has no diagnosis, treatment, language-model advice or additional medical rules. Unsupported prose stays unknown. Duration must be filled if unknown.
* User reviews transcript, extracts, edits structured answers, then explicitly confirms. Backend 15-minute random proof binds the exact questionnaire. Re-extraction revokes proof; changes require reconfirmation. Single-process, bounded in-memory hashes/candidates/metadata only; no tokens in SQLite. Not authentication or clinical consent certification.
* `result.input_metadata` adds method/STT/language/extraction/confirmation/correction/mock fields. Saved VOICE timelines include actual pre-pipeline steps. A separate append-only `voice_attempts` table records successful/failed STT metadata without creating a medical result for failures. Old audits default to TYPED metadata.
* Browser speech synthesis reads the exact final fixed English message only on click. Browser/OS voices may use external network services. No translation or changed referral meaning is generated.
* Baseline: 198 backend and 40 frontend tests passed. Current final verification and file manifest are in docs/PHASE7_REPORT.md. Real Whisper tested with synthetic English speech; English/Romanized Hinglish extraction fixtures are engineering tests, not human accent accuracy evidence. Physical microphone and live Hinglish/Hindi/Indian-accent accuracy are not validated.
* Browser audio capped at 30 seconds / approximately 938 KiB; no resumable upload or full offline app. Both retry and typed fallback remain available. Sessions expire/restart safely; no guessed continuation.
* Production IVR integration, live phone number and telephony deployment remain future work. No real phone calls, clinical validation, autonomous diagnosis or treatment were added. Work stops after Phase 7.

* Final verification 2026-09-23: 236 backend tests, 51 frontend tests and production build passed. Browser synthetic-audio end-to-end flow and exact-message TTS controls verified. Eight protected Phase 5 file hashes unchanged. See Phase 7 report for device/language limitations and the complete handoff.


## Phase 8 final verification — 2026-09-24

- Baseline 236 backend / 51 frontend tests; final 244 / 59 passed. Build and dependency consistency passed; two existing TestClient deprecations remain.
- All eight Phase 5 protected file hashes unchanged; no new medical rules or major features.
- Real local C/E image demo cases succeeded. Priority stayed Priority. Browser dark-image gate skipped AI; replacing with a clear synthetic fixture completed real inference and required Human Review.
- Real AudioWorklet capture of synthetic speech, local Whisper transcription, visible transcript correction, conservative extraction and explicit confirmation produced a saved Human Review result. Synthetic speech is not physical microphone or accent validation.
- Browser typed result, exact-message TTS state, immutable audit and independent Reviewed follow-up verified; original result unchanged.
- Representative 390×844, 768×1024, 1280×900 layouts had no horizontal document overflow. Light/dark states inspected; test tab reported no warning/error console logs.
- Existing user database preserved; reset tested only on temporary fixtures. Derived results remain sensitive if real data is entered; no production auth/privacy compliance claim.
- All final documentation is in README and docs/FINAL_PROJECT_REPORT.md, DEMO_GUIDE.md, JUDGE_FAQ.md. Stop after Phase 8.


## User-requested Tamil/Tanglish accessibility update

- Added Tamil (`ta`) and Tanglish (`tanglish`, mapped to automatic detection) speech options using the existing Whisper adapter.
- Conservative Tamil-script and Romanized Tamil candidates, explicit negation and isolated duration phrases; mandatory confirmation and shared referral rules unchanged.
- Tamil/Tanglish examples and scope shown in voice UI. Referrals/TTS remain English; full UI translation is not implemented.
- 255 backend tests / 59 frontend tests and build pass. Text/API routing tested; real Tamil speech accuracy remains unvalidated.


## Patient-facing UI and localization (24 September 2026)

The frontend now includes English, Tamil and Hindi interface selection through bundled react-i18next resources, patient-focused navigation and responsive light/dark styling. Fixed referral translations affect display only; backend codes, safety rules and stored audits remain unchanged. Read-aloud uses the exact displayed translation when a matching browser voice is available. This supersedes earlier English-only interface/readback descriptions; experimental speech-input limitations still apply. See [UI localization handoff](docs/UI_LOCALIZATION_REPORT.md) for the file inventory, verification and limitations.
