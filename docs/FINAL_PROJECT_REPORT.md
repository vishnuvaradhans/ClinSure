# ClinSure — final project report and Phase 8 handoff

## 1. Overall status

**PHASE 8 COMPLETE — HACKATHON PROTOTYPE COMPLETE.** Final verification performed 2026-09-23/24. This is a local, fictional-data engineering prototype, not a clinically validated or production healthcare system. Phase 8 is the final hackathon phase; no additional phase is proposed.

All eight phases integrate: foundation/contracts; questionnaire; quality gate; configured image signals; deterministic uncertainty/referral safety; audit/follow-up; reviewed voice accessibility; final integration and polish.

## 2. Files created in Phase 8

- `frontend/src/components/ScreeningProgress.jsx`
- `frontend/src/services/progress.js`
- `frontend/src/services/progress.test.js`
- `backend/scripts/prepare_demo.py`
- `backend/tests/test_final_integration.py`
- `docs/FINAL_PROJECT_REPORT.md`
- `docs/DEMO_GUIDE.md`
- `docs/JUDGE_FAQ.md`

Generated build outputs, local logs, SQLite demo rows and ignored synthetic test media are runtime artifacts, not source deliverables.

## 3. Files modified in Phase 8

| Files | Final change |
|---|---|
| `backend/app/services/symptom_extractor.py`, `backend/tests/test_voice.py` | Fixed compound-negation splitting; ambiguous clauses stay Unknown, with regressions |
| `backend/app/services/speech_to_text.py` | Hidden Windows inference worker console |
| `backend/scripts/demo_database.py` | Reject unrelated files/active SQLite sidecars; archive recognized demo DB with explicitly confirmed CLI flags; close read connection before Windows rename |
| `backend/.env.example` | Grouped actual supported application/database/model/voice/demo settings |
| `backend/app/main.py` | Phase 8 API description |
| `frontend/src/services/voice.js`, `voice.test.js` | Native-rate resumed AudioContext before permission wait; signal callback and cleanup; actionable transcription errors |
| `frontend/src/components/VoiceInput.jsx`, `voice.css` | Recording signal feedback and local playback before explicit upload |
| `frontend/src/pages/Questionnaire.jsx` | Actual observed stages, Voice entry, correct reset/edit behavior |
| `frontend/src/pages/Dashboard.jsx` | Three entry actions, final milestone, future-production wording |
| `frontend/src/components/ScreeningResult.jsx` | Saved-result stage presentation |
| `frontend/src/styles.css` | Responsive stages/actions, focus/readability, system fonts without external font request |
| `frontend/tests/voice-smoke.jsx` | Forward signal-level callback in synthetic AudioWorklet harness |
| `README.md`, `PROJECT_CONTEXT.md` | Final setup, architecture, limits, status and handoff |

No new medical rule, diagnostic model or major feature was added. No dependency upgrades were required. The working directory has no Git metadata, so this is a task manifest rather than a Git diff claim.

## 4. Final architecture

Typed answers and reviewed voice answers join one backend schema. Voice runs local STT, editable transcript, constrained extraction and explicit exact-answer confirmation. Backend validation precedes optional image quality. Rejected images return terminal retake without model or referral. Approved images go to the explicitly configured image adapter. The unchanged questionnaire engine establishes baseline urgency, uncertainty/compatibility engines supply safety facts, and the deterministic referral engine selects the final message. Minimal result/audit persistence happens after the decision; a storage error cannot lower or suppress its urgency. Follow-up state is separate. TTS reads the existing message only.

The complete executable-order Mermaid diagram is in [README](../README.md#architecture). Notable boundaries: no referral rules in React; no free-text diagnosis; no hidden real-to-mock fallback; no inference after a failed image gate.

## 5. Final folder structure

```text
backend/app/{config,models,routes,services}/
backend/app/main.py
backend/scripts/{download_model,download_voice_model,demo_database,prepare_demo}.py
backend/tests/                    # 244 passing checks
backend/data/                     # ignored local runtime data
backend/requirements*.txt
frontend/src/{components,pages,services}/
frontend/src/{styles,theme}.css
frontend/tests/voice-smoke.{html,jsx}
frontend/package.json + package-lock.json
scripts/make_voice_fixture.ps1
docs/PHASE3_REPORT.md ... PHASE7_REPORT.md
docs/phase5-safety-baseline.json
docs/{FINAL_PROJECT_REPORT,DEMO_GUIDE,JUDGE_FAQ}.md
README.md
PROJECT_CONTEXT.md
```

Phase 1/2 history lives in PROJECT_CONTEXT; no separate reports were present.

## 6. Features implemented

Responsive light/dark dashboard, typed questionnaire, optional image upload/preview, bounded decoding/quality gate, real local image adapter and explicit hosted/mock modes, uncertainty/domain reasons, conservative human escalation, fixed referral messages, patient/developer separation, persisted case details, immutable audit, filters, mock follow-up, voice capture/playback/transcription/correction/extraction/confirmation, exact-message read-aloud and visible failure/retry states.

Progress comes from actual backend events or returned results. Model processing is not shown complete before a result; a terminal gate shows downstream stages skipped. A network failure does not fabricate a final referral. External font loading was removed to reduce connectivity dependence. The browser still needs a reachable API.

## 7. Safety invariants preserved

1. No diagnosis or treatment generation.
2. Model scores are not disease probabilities.
3. AI cannot downgrade questionnaire urgency.
4. Bad image quality means zero model calls and no final referral for that submission.
5. Missing, uncertain or unsupported evidence stays conservative.
6. Backend rules exclusively choose the final referral.
7. Identical confirmed typed/voice answers use the same engine.
8. Voice requires explicit confirmation bound to the exact request.
9. TTS speaks the existing fixed message without paraphrase/advice generation.
10. Follow-up edits cannot rewrite original decision/audit data.

SHA-256 verification matched **all eight protected Phase 5 files** against `docs/phase5-safety-baseline.json`. This complements behavior tests; it is not a clinical assurance.

## 8. Image model configuration

`ENABLE_IMAGE_MODEL=false` safely by default. Final real checks explicitly enabled `MODEL_MODE=local`, pinned `gianlab/swin-tiny-patch4-window7-224-finetuned-skin-cancer` at `3b408dc64c66e7a39c86b87d2283146821a8be28`, 45-second timeout and zero retry. Downloads are an explicit setup step; workers use cached weights offline. Hosted mode is `huggingface` with server-only compatible HTTPS URL/token. Mock mode is visibly fake. No fallback substitutes a mock for failed real inference.

Top-score 0.80, margin 0.20 and sum tolerance 0.01 are engineering checks in source, not clinically calibrated cutoffs. Every image remains domain-unverified. Unsupported symptom/class comparison is explicitly unavailable. A high score cannot remove human review or reduce priority.

## 9. Voice configuration

`STT_MODE=local`, pinned `openai/whisper-tiny` at `169d4a4341b33bc18d8881c4b69c2e104e1cc0af`; `SYMPTOM_EXTRACTION_MODE=rules`; `TTS_MODE=browser`. Explicit mock/disabled STT/TTS exist. WAV is bounded PCM16 mono 16 kHz, up to 30 seconds / 960,044 bytes; one STT worker per process with a 90-second bound. Temporary confirmation sessions are limited and expire after 15 minutes. A backend restart requires new voice processing/confirmation.

The compound-negation bug is fixed: splitting “no fever and swelling” previously risked making swelling positive. Such ambiguous compound statements now remain Unknown. Native-rate audio capture is resumed before the asynchronous microphone permission wait and resampled for the backend. The user can see signal level and play a recording locally before upload. This improves diagnosis of silent capture but does not prove a particular user's microphone issue was fixed.

## 10. Database and audit configuration

Default SQLite path: `backend/data/clinsure-demo.sqlite3`, override `CLINSURE_DB_PATH`. Default `CLINSURE_SEED_DEMO=true` adds five idempotent labeled fixtures. Final preparation adds three stable C/E/F cases for an explicit local or mock mode without clearing existing data. Voice F seed confirmation is scripted and labeled as such.

Decisions/audits and voice-attempt metadata are immutable through SQLite triggers; follow-up is a separate revisioned record. Raw patient identifiers, descriptions, age, image/audio bytes, transcript and confirmation tokens are not stored in decision summaries. Derived findings and notes are still potentially sensitive. There is no authentication or encryption at rest. Reset requires both CLI flags, stopped database users and a recognized ClinSure file; it archives rather than deletes the original and refuses unrelated files or active sidecars. Existing user cases were not reset during final verification.

## 11. Demo scenarios

| Scenario | Preparation | Expected result |
|---|---|---|
| A Standard | Base Routine referral seed / pain-only typed form | Routine Review |
| B Bad image | Base retake seed / dark synthetic fixture | Retake, AI skipped, no referral |
| C Configured real image | `prepare_demo --mode local` | Real inference success, Human Review due to unverified domain |
| D Uncertain signal | Explicit mock 0.6/0.4 base seed | Human Review, mock/uncertainty visible |
| E Priority + image | Real local image with bleeding flag | Priority remains; additional human-review flag |
| F Voice | Local synthetic speech or explicit mock seed | Confirmation metadata, same shared rules |

The five base seeds also include priority and completed mock follow-up. Synthetic images are checkerboards, not clinical examples. Local model results demonstrate wiring and safety behavior only.

## 12. Commands to run

From the root, after installing README dependencies and downloading weights:

```powershell
$env:ENABLE_IMAGE_MODEL='true'
$env:MODEL_MODE='local'
$env:STT_MODE='local'
$env:SYMPTOM_EXTRACTION_MODE='rules'
$env:TTS_MODE='browser'
.\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

In a second terminal: `cd frontend` then `npm run dev`. Open `http://127.0.0.1:5173/`. Full clean installation, environment groups, model downloads, optional mock setup and safe reset commands are in README. Backend `.env.example` is a template; it is not automatically loaded.

## 13. Test/build and end-to-end evidence

Baseline before Phase 8 changes: **236 backend / 51 frontend passing**. Final: **244 backend / 59 frontend passing**, production Vite build successful, `pip check` reports no broken requirements, `npm ls --depth=0` resolves all direct dependencies. Two existing TestClient deprecation warnings remain (httpx integration and BlockingPortal alias). No dependency migration was needed for this scope.

Commands: `.venv\Scripts\python.exe -m pytest backend/tests -q`; `.venv\Scripts\python.exe -m pip check`; from frontend `npm test`, `npm run build`, `npm ls --depth=0`. Final build is approximately 289 kB JS / 91 kB gzip, 28 kB CSS / 7 kB gzip; hashed filenames are build-dependent.

| Journey / check | Actual evidence |
|---|---|
| Typed → referral | Browser submitted all-negative fictional form, returned Self Care with image/AI skipped; saved case `2dc1a19c-93df-4d4d-a608-8538e320bd5f` |
| Bad image → retake | Browser dark-PNG upload returned retake, model and safety skipped, no referral; case `f5112c97-c0dd-4ae5-b117-16ddc4936dff`; backend tests assert zero model calls |
| Approved image → real AI | Local C preparation succeeded with cached real model, Human Review; case `6c92ae07-49f4-5641-93f2-31124274893f`; live browser replacement also observed quality Completed then AI Processing then completed with Human Review, case `8b6f9911-fb8e-4516-8dfa-5bb6519267de` |
| Uncertainty → human | Explicit mock seed and safety regression tests cover low confidence, close scores, malformed outputs, unverified domain and unavailable comparison |
| Priority → no downgrade | Real local E case `7d4a8a77-1c3d-53f8-b66b-ea289208edfe` remained Priority with human review; inspected rendered case; invariant regressions pass |
| Voice → review → confirm → referral | Real AudioWorklet captured generated fictional speech without a physical microphone; local Whisper returned a candidate. “4 3 days” was visibly corrected to “For 3 days.” Extraction retained swelling/redness Yes, fever No, other fields Unknown; explicit UI confirmation produced Human Review case `19b6d441-9b4e-4026-91d9-b4e77753a464` |
| Audit/follow-up | Browser opened saved audit, changed only fictional QA case follow-up to Reviewed, received saved confirmation and unchanged original referral |
| TTS | Browser explicit play entered “Reading the exact written message”; automated tests prove exact text, pause/resume/stop/replay and safe error behavior. No claim of physical speaker audibility |
| Responsive/accessibility | Browser inspected 390×844 phone, 768×1024 tablet and 1280×900 desktop; no document horizontal overflow in inspected form/result/audit views. Light/dark screenshots inspected; labels, headings, radio groups, disabled confirmation and focus-to-result visible in accessibility tree |
| Failure behavior | API/service tests cover backend unavailable, malformed/truncated responses, image rejection, model timeout/unavailable, microphone permission failure, silent audio, STT failure, TTS failure, missing cases, stale follow-up and database failure |
| Demo reset | Temporary test DB archived and reseeded; unrelated text file refused and preserved. No reset of user's local DB |

Browser checks are representative, not a comprehensive device/accessibility certification. Live inference and synthetic voice checks are separate from mocked unit tests. A physical microphone, noisy field speech, accent coverage, hosted provider and real clinical data were not validated. No real patient data was used in these checks.

## 14. Security/privacy checks

Reviewed server-side schema/file bounds, fail-closed provider modes, explicit origins, hosted HTTPS/no redirect behavior, sanitized errors, SQL parameter binding, immutable triggers and separate follow-up revisions. Checked source for embedded credentials and debug content logging; no hardcoded secret was found. Frontend has no model token. Backend secrets are environment-only and not returned in model errors. Raw uploads are in memory; model workers consume data without retaining raw media. External font request removed. Dependency consistency passed; this was not a vulnerability scan, penetration test or compliance audit.

Remaining gaps: authentication/authorization, encryption, production abuse/rate controls, formal retention/deletion, durable distributed voice sessions, protected backups, consent and regulatory review. Browser/OS TTS may use network services. CORS does not prevent direct API access. Keep this demo loopback-only and fictional.

## 15. Known limitations

No clinical validation or diagnosis; no demographic adaptation; incomplete warning-sign coverage; no calibrated probabilities or verified image domain; no validated clinical contradiction mapping; no general smartphone/wound model; narrow lexical speech extraction and unvalidated multilingual/accent performance; no proof of physical device reliability; no clinician notification, appointments or hospital integration; no fully offline mobile deployment; no production healthcare security/compliance. Local immutable records are not administrator-proof. Synthetic success is engineering evidence only.

## 16. Future production work

Clinician-designed and prospectively validated referral pathways, calibration, smartphone-specific datasets, skin-tone evaluation, hospital/ABDM/EHR integration, authenticated roles, independent security/privacy review, real telephony/IVR, edge inference, multilingual expansion and field trials. These remain documented future work, not another hackathon development phase.

## 17. Exact 3–5 minute demo

Use [DEMO_GUIDE](DEMO_GUIDE.md): 0:00 dashboard/safety idea; 0:25 typed routine case; 1:05 bad-image gate; 1:30 real image/domain uncertainty; 2:00 explicitly mock low-confidence case; 2:25 priority non-downgrade; 2:50 reviewed voice/confirmation/read-aloud; 3:50 audit and mock follow-up. Finish at 4:30. The guide includes setup, exact input, what to say and transparent failure fallbacks.

## 18. Completion statement

The eight-phase hackathon prototype is complete with the documented engineering verification and limitations. No Phase 9, new clinical intelligence, autonomous diagnosis or unrelated feature is included. Production and clinical work remain future work. README, final report, demo guide, judge FAQ and project context constitute the final handoff.
