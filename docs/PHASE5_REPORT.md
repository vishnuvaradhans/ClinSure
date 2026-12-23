# Phase 5 report: uncertainty and unified referral

Completed 2026-09-21. Phase 1-4 functionality was inspected and baseline suites passed before architectural changes. This phase adds deterministic safety processing to the existing pipeline; it does not rebuild the app.

## 1. Files created

- `backend/app/config/safety.py`
- `backend/app/models/referral.py`
- `backend/app/models/safety.py`
- `backend/app/services/uncertainty_engine.py`
- `backend/app/services/contradiction_detector.py`
- `backend/app/services/referral_engine.py`
- `backend/tests/test_safety.py`
- `frontend/src/components/SafetyDetails.jsx`
- `frontend/src/services/safetyContract.js`
- `docs/examples/phase5-priority-low-score.json`
- `docs/examples/phase5-model-unavailable.json`
- `docs/examples/phase5-live-local.json`
- `docs/PHASE5_REPORT.md`

## 2. Files modified

- `README.md`
- `PROJECT_CONTEXT.md`
- `backend/app/models/screening.py`
- `backend/app/services/screening.py`
- `backend/app/services/triage_engine.py`
- `backend/app/main.py`
- `backend/tests/test_api.py`
- `backend/tests/test_image_api.py`
- `backend/tests/test_image_model.py`
- `frontend/index.html`
- `frontend/src/components/ScreeningResult.jsx`
- `frontend/src/components/AIAnalysis.jsx`
- `frontend/src/components/ImageQualityFeedback.jsx`
- `frontend/src/pages/Dashboard.jsx`
- `frontend/src/pages/Questionnaire.jsx`
- `frontend/src/pages/questionnaire.css`
- `frontend/src/services/api.js`
- `frontend/src/services/api.test.js`

The triage-engine change is documentation only. Existing questionnaire rules, image-quality algorithms, model adapters, dependencies, request routes and progress transport remain. Earlier image-response tests were updated where Phase 5 intentionally changes final human-review behavior; questionnaire-only expectations remain preserved.

## 3. Final folder structure

Source tree excludes virtual environments, dependencies, builds, caches, logs and private environment files.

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
|   |   |   |-- image_model.py
|   |   |   |-- image_quality.py
|   |   |   |-- referral.py
|   |   |   |-- safety.py
|   |   |   `-- screening.py
|   |   |-- routes/
|   |   |   |-- __init__.py
|   |   |   `-- api.py
|   |   |-- services/
|   |   |   |-- __init__.py
|   |   |   |-- contradiction_detector.py
|   |   |   |-- image_model.py
|   |   |   |-- image_quality.py
|   |   |   |-- local_model_worker.py
|   |   |   |-- referral_engine.py
|   |   |   |-- screening.py
|   |   |   |-- screening_input.py
|   |   |   |-- screening_stream.py
|   |   |   |-- triage_engine.py
|   |   |   `-- uncertainty_engine.py
|   |   |-- __init__.py
|   |   `-- main.py
|   |-- scripts/
|   |   `-- download_model.py
|   |-- tests/
|   |   |-- generated/
|   |   |   |-- synthetic-blurred.png
|   |   |   |-- synthetic-bright.png
|   |   |   |-- synthetic-clear.jpg
|   |   |   |-- synthetic-clear.png
|   |   |   |-- synthetic-corrupted.png
|   |   |   |-- synthetic-dark.png
|   |   |   |-- synthetic-low-contrast.png
|   |   |   `-- synthetic-small.png
|   |   |-- __init__.py
|   |   |-- conftest.py
|   |   |-- image_samples.py
|   |   |-- test_api.py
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
|   |   `-- phase5-priority-low-score.json
|   |-- PHASE3_REPORT.md
|   |-- PHASE4_REPORT.md
|   `-- PHASE5_REPORT.md
|-- frontend/
|   |-- src/
|   |   |-- components/
|   |   |   |-- AIAnalysis.jsx
|   |   |   |-- ImageQualityFeedback.jsx
|   |   |   |-- ImageUpload.jsx
|   |   |   |-- ModuleCard.jsx
|   |   |   |-- SafetyDetails.jsx
|   |   |   |-- ScreeningResult.jsx
|   |   |   `-- SystemStatus.jsx
|   |   |-- pages/
|   |   |   |-- Dashboard.jsx
|   |   |   |-- Questionnaire.jsx
|   |   |   `-- questionnaire.css
|   |   |-- services/
|   |   |   |-- api.js
|   |   |   |-- api.test.js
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

## 4. Uncertainty logic

The orchestrator collects questionnaire triage, image quality and structured model output, then calls uncertainty, compatibility and the final referral service. A failed quality gate still returns the existing terminal retake response before inference or safety assessment.

Uncertainty independently revalidates structured output and checks missing output, inference errors, empty/incomplete/duplicate class distributions, unknown labels, score totals, disagreement between top fields and distribution, invalid modes, mock output and unverified checkpoint identity. It sorts scores and calculates the top-two margin from unrounded values. Failed output retains its machine-readable model error; malformed output records MODEL_OUTPUT_INCOMPLETE. No entropy is implemented.

Every current uploaded image remains domain UNVERIFIED with MODEL_DOMAIN_UNCERTAIN: there is no trustworthy acquisition metadata or domain detector. Sharpness and high scores cannot establish dermoscopic suitability. A technical unsupported-input error does not prove anatomical domain mismatch. No public request field can bypass this policy. Missing optional images are NOT_APPLICABLE, not inference failures.

## 5. Thresholds and configuration

`backend/app/config/safety.py` defines immutable, validated `SafetyThresholds` and policy version `phase5-v1`. Change centrally and restart the backend.

| Setting | Value | Effect |
| --- | --- | --- |
| model_confidence | 0.80 | Scores below threshold add LOW_MODEL_CONFIDENCE |
| top_score_margin | 0.20 | Top-minus-second below threshold adds SMALL_TOP_SCORE_MARGIN |
| score_sum_tolerance | 0.01 | Full distribution must sum to approximately one |

A 1e-12 equality tolerance handles floating-point noise at score/margin boundaries only. Meeting numerical thresholds never verifies domain or clinical reliability.

**Model confidence is not disease probability. Prototype safety thresholds are engineering thresholds and have not been clinically validated.**

## 6. Contradiction logic

Current lesion classes cannot defensibly be mapped to general questionnaire symptoms. Image cases therefore return COMPARISON_UNAVAILABLE with reason codes; insufficient questionnaire/model information is separately recorded. No-image comparison is NOT_APPLICABLE. No disease-to-symptom rules, medical contradictions or claimed absence of contradiction are fabricated.

Typed future conflict states and rule IDs support later clinically reviewed rules. The current detector never emits a conflict. A synthetic rule-backed conflict is tested at the referral-engine boundary; this is not an implemented clinical rule.

## 7. Unified referral rules

Only `services/referral_engine.py` determines a completed final referral. Model labels and model-generated text never become advice. Messages come from fixed Python templates. React renders and validates the response; it makes no referral decision.

| Questionnaire baseline | Image caution | Final referral |
| --- | --- | --- |
| SELF_CARE | Required | HUMAN_REVIEW |
| HUMAN_REVIEW | Required | HUMAN_REVIEW |
| ROUTINE_REVIEW | Required | ROUTINE_REVIEW + human-review flag |
| CLINICAL_REVIEW | Required | CLINICAL_REVIEW + human-review flag |
| PRIORITY_REVIEW | Required | PRIORITY_REVIEW + human-review flag |
| Any level | No image | Existing questionnaire behavior |

Image safety codes merge with baseline codes without duplicates. Metadata independently retains baseline reasons, policy version, review triggers, urgency preservation and whether AI was used as medical evidence (currently always false). Reliability signals cause caution; class predictions are never trusted medical evidence.

Completed responses retain old fields and add typed `uncertainty`, `contradiction` and `safety`. Retake responses have null safety/model/referral fields. The new frontend intentionally rejects completed responses from a stale Phase 4 backend because the required safety contract is missing.

## 8. Human-review rules

Incomplete questionnaire information, required model failure/missing output, mock signals, uncertainty, unverified/unsupported domain, unavailable comparison and future rule-supported conflicts require review. Every current quality-approved upload requires review because its domain remains unverified, even when scores are high. No-image requests preserve their existing flag and referral behavior.

Priority keeps **Prompt medical evaluation is recommended.** Human review never replaces this with a wait instruction. The UI explicitly says not to wait for separate review and that the prototype does not contact a clinician or book a review. There is no review queue.

## 9. Example decision paths

| Input | Quality/model | Uncertainty/comparison | Final |
| --- | --- | --- | --- |
| Priority questionnaire | Pass; top .536, second .239, margin .297 | Low score + unverified domain; unavailable comparison | PRIORITY_REVIEW; human review true |
| Self-care questionnaire | Pass; MODEL_UNAVAILABLE | Failure + unverified domain; unavailable comparison | HUMAN_REVIEW |
| Routine questionnaire | Pass; top .95 | Domain still unverified; unavailable comparison | ROUTINE_REVIEW; human review true |
| No structured trigger | No image | NOT_APPLICABLE | Original SELF_CARE message and flag |
| Any questionnaire | Quality fails | Model and safety assessment skipped | Existing image_retake_required; no final referral |

Full response examples:

- [Priority with .536 score](examples/phase5-priority-low-score.json): controlled test fixture, not actual model inference.
- [Unavailable model](examples/phase5-model-unavailable.json): controlled failure fixture.
- [Live local inference](examples/phase5-live-local.json): actual pinned local model on a synthetic checkerboard, top .654187; preserves priority and adds human review. This is an execution check, not a medical experiment.

The developer/demo disclosure starts collapsed and includes questionnaire, quality, AI score, uncertainty, comparison, final referral and human-review steps. It also shows metrics, thresholds, domain, rule IDs, reason codes and urgency preservation. Patient-facing referral and human review appear first; technical model details stay inside the disclosure.

## 10. Test results

- Before architectural changes: **117 backend tests and 23 frontend tests passed**.
- Final: **171 backend tests and 27 frontend tests passed**.
- Vite production build and Python dependency check passed.
- Two existing upstream TestClient deprecation warnings remain.
- New safety tests include malformed/missing/failing outputs, score/margin boundaries, domain uncertainty, no invented class conflicts, disabled/mock behavior, priority with high and low scores, incomplete questionnaire, quality-gate early return and rejection of client safety overrides.
- Explicit invariant covers **115 combinations**: all five referral levels across 23 model scenarios (all seven classes at three score patterns, missing output and failure). External model calls are mocked in unit tests.
- Live browser verified actual local-model priority plus human review, dominant urgent text, collapsed technical details, expanded decision path, model-disabled conservative fallback and questionnaire-only fallback. Desktop and 390px mobile decision details were inspected without horizontal overflow. Quality-failure regression is covered by backend tests; its Phase 3/4 browser verification remains recorded in earlier reports.
- Demo backend restored to enabled local inference after failure-mode testing. Default configuration files remain unchanged; model enablement is a process setting.

## 11. Known limitations

No clinically validated thresholds, comparison rules, domain detector or prospective validation exists. The dermoscopic research classifier is not validated for ordinary smartphone/wound photos. Every current image requiring review is intentional conservative behavior, not a measured clinical performance claim. Fixed questionnaire rules remain a hackathon prototype and do not analyze free text. Human review is metadata and UI messaging only; there is no clinician routing or guaranteed follow-up. Hosted inference was not live-certified. No uploaded patient images were used for verification.

## 12. Non-downgrade confirmation

**Image AI cannot reduce questionnaire urgency in the implemented final-referral pipeline.** The engine starts with the questionnaire level, only changes SELF_CARE upward to HUMAN_REVIEW, and asserts final severity >= baseline severity at runtime. Engineering ranks are SELF=0, HUMAN=ROUTINE=1, CLINICAL=2, PRIORITY=3. Human review is a workflow requirement rather than another urgent tier. Tests exercise every baseline level. A quality retake has no final referral and is explicitly outside this completed-referral invariant.

## 13. Scope boundary

**Phase 6 has not been started. Phase 7 has not been started.** No database-heavy audit system, doctor dashboard, follow-up tracker, speech-to-text, Whisper, TTS, IVR, voice workflow, diagnosis or treatment recommendations were added. Work stops after Phase 5.
