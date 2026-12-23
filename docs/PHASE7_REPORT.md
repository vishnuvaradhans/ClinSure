# Phase 7 — Voice Accessibility

Implementation: 2026-09-22; final verification: 2026-09-23. Browser voice input is implemented around the existing safety pipeline. Physical microphone/accent validation remains a manual limitation, clearly distinguished from the successful synthetic browser test. No later phase or live telephony integration was added.

## 1. Files created

- `backend/app/models/voice.py` — strict transport, candidate and audit metadata schemas.
- `backend/app/routes/voice.py` — configuration, bounded WAV transcription, extraction and confirmation endpoints.
- `backend/app/services/speech_to_text.py` — local/mock/disabled STT adapter, audio validation, concurrency bound and timeout.
- `backend/app/services/whisper_worker.py` — isolated offline CPU Whisper inference and acoustic language detection.
- `backend/app/services/symptom_extractor.py` — conservative explicit-clause extraction only.
- `backend/app/services/voice_sessions.py` — bounded ephemeral confirmation proofs bound to exact questionnaires.
- `backend/scripts/download_voice_model.py` — explicit pinned model download.
- `backend/tests/test_voice.py` — 38 new voice regression cases.
- `frontend/public/voice-recorder.js` — AudioWorklet PCM capture without speaker output.
- `frontend/src/services/voice.js` — recording/WAV encoding, voice API and candidate validation.
- `frontend/src/services/textToSpeech.js` — exact-message browser/mock/disabled readback adapter.
- `frontend/src/services/voice.test.js` — 11 new browser-adapter/API tests.
- `frontend/src/components/VoiceInput.jsx`, `ReadAloud.jsx`, `voice.css` — accessible voice/review/readback controls and dark palette.
- `frontend/tests/voice-smoke.html`, `voice-smoke.jsx` — development-only synthetic MediaStream harness reusing the production questionnaire; excluded from the Vite production build.
- `scripts/make_voice_fixture.ps1` — Windows synthesized fictional English test fixture generator; never opens a microphone.
- `docs/PHASE7_REPORT.md` — this handoff.

## 2. Files modified

- `backend/app/models/screening.py` — optional method/proof input and typed-default result metadata; existing fields preserved.
- `backend/app/routes/api.py` — verify voice proof before JSON or NDJSON screening.
- `backend/app/services/recorded_screening.py` — verify, call unchanged service, attach metadata, then persist.
- `backend/app/services/audit_service.py` — prepend actual voice stages only for confirmed VOICE cases.
- `backend/app/services/case_store.py` — append-only metadata-only STT attempt table and best-effort persistence.
- `backend/app/main.py` — register voice routes and update API description.
- `backend/.env.example` — STT/extraction/TTS mode documentation.
- `backend/tests/test_api.py` — extend expected response-field set for additive input metadata.
- `frontend/src/pages/Questionnaire.jsx` — choose input method, accept candidate answers, unknown radios, mandatory review and confirmation; reuse existing submission/image flow.
- `frontend/src/components/ScreeningResult.jsx` — read-aloud, mock-voice provenance and accurate structured-answer notice.
- `frontend/src/pages/CaseDetails.jsx` — display voice audit metadata.
- `frontend/src/pages/Dashboard.jsx` — Phase 7 milestone; phone/IVR remains explicitly future work.
- `frontend/src/services/api.js` — safe voice expiry/review/busy messages.
- `README.md`, `PROJECT_CONTEXT.md`, `.gitignore` — setup, verified scope, limitations and ignored synthetic fixture.

No new package dependency was needed; local STT reuses the existing pinned Torch/Transformers installation. Cached model weights are outside the project source tree. The temporary generated speech fixture was deleted after testing. Existing demo cases were not reset; the synthetic verification case remains visibly a submitted demo case.

## 3. Final architecture

```text
Browser microphone -> AudioWorklet -> mono PCM16 WAV
    -> STT adapter -> editable transcript
    -> constrained Candidate -> editable shared questionnaire
    -> explicit review -> backend questionnaire-bound confirmation proof
                                     |
Typed questionnaire -----------------+
                                     v
                       existing /api/screening route
                                     v
           unchanged quality gate / image model / questionnaire rules
                                     v
                   unchanged deterministic Phase 5 safety decision
                                     v
               Phase 6 persistence + voice metadata -> fixed message
                                     v
                       explicit exact-message browser TTS
```

The transport boundary exposes `/api/voice/config`, `/transcribe`, `/extract` and `/confirm`. Core Phase 5 services are unchanged. Audio never enters the image adapter.

## 4. STT implementation

Actual `openai/whisper-tiny`, pinned to revision `169d4a4341b33bc18d8881c4b69c2e104e1cc0af`, using local cached safetensors, CPU and Transformers 4.57.6/Torch 2.10.0. Download is an explicit setup action. Runtime inference is offline, uses stdin/in-memory PCM, rejects bad format/truncated/too-short/near-silent audio, limits one worker per server process and kills it on a 90-second timeout. Acoustic language detection is independent of the optional language hint. Success and failure have validated structured contracts; failure never returns guessed text or a session.

`STT_MODE=local|mock|disabled` defaults to local. Mock returns one explicitly fake transcript and remains labeled through the saved result. No real-to-mock fallback exists.

## 5. Symptom extraction

`SYMPTOM_EXTRACTION_MODE=rules` uses a small deterministic explicit-phrase vocabulary; no LLM is involved. One isolated symptom statement per clause and separate duration statements work best. Limited Romanized Hinglish vocabulary is included. Uncertain, historical, other-person, conflicting or unsupported clauses remain unknown. No diagnosis, treatment, referral text or new medical rule is generated. All 12 candidate keys must be present, nullable and type-correct; malformed or extra-key adapter output is rejected on the backend and client.

## 6. Confirmation workflow

The user edits/reviews the transcript, explicitly requests extraction, corrects the displayed structured values, checks a review checkbox and chooses **Confirm & Continue**. Changing form answers clears the checkbox; changing transcript text invalidates the candidate. The backend requires an extracted session before issuing a random proof bound to the exact canonical questionnaire. Changed values, expired sessions, absent proof and re-extraction invalidate previous approval. Confirmed requests enter the original JSON/multipart screening endpoint.

This is an application workflow boundary, not identity authentication or a clinical consent system. A dishonest client can still submit ordinary typed data; production authentication and abuse protection are out of scope. Sessions are bounded to 128, expire after 15 minutes and do not survive restart or span multiple workers. Expired hash/candidate metadata is purged on the next operation.

## 7. UNKNOWN handling

Unmentioned symptoms are `null`, displayed as Unknown, never silently false. Explicit supported negations produce false. Unknown duration stays blank and must be supplied before submitting. The existing incomplete-questionnaire logic handles remaining unknown symptoms; an urgent known answer still preserves its higher referral priority.

## 8. TTS implementation

The equivalent frontend adapter passes exactly `result.message` into `SpeechSynthesisUtterance`. English/Indian-English voices are preferred if available. No automatic playback, translation, rewriting, summarizing or softened urgency. Read Aloud/Replay, Pause, Resume and Stop are available. `TTS_MODE=browser|mock|disabled`; mock visibly states no speech was generated. Written results remain independent of speech availability.

## 9. Voice audit fields

Saved `result.input_metadata`: input method, STT status, detected language if available, extraction status/completeness, confirmed flag, transcript edited, symptoms corrected, and mock flag. Timeline adds actual transcription, extraction and confirmation before the original steps. Existing safety reasons/final referral remain intact. Old records load with typed-default metadata.

Separate append-only SQLite `voice_attempts` records STT success/failure timestamp, status, language, error code and mock flag. Failures do not create screening cases. Invalid transport requests rejected before STT are not transcription attempts. Attempt storage status is returned; database failure never fabricates a referral or changes STT output. No raw input or token is stored in either audit path.

## 10. Errors and fallback

Unsupported/denied microphone, audio validation errors, missing cached model, busy worker, timeout, interrupted requests, expired sessions and malformed extraction all have visible failure paths. Recording can retry; transcript remains editable on extraction failure; typed entry remains available. Switching to typed clears extracted answers. A TTS failure does not hide written advice. Unknown provider modes fail closed and do not manufacture demo data.

## 11. Browser demo steps

1. Start backend/frontend as documented in README; download the voice model once.
2. Open the questionnaire, choose **Speak Symptoms**, allow the browser microphone and record a fictional example for up to 30 seconds.
3. Stop and **Submit recording**. Example: “I have swelling. I have redness. For three days. I do not have fever.”
4. Correct the transcript, choose **I reviewed the transcript · Extract answers**.
5. Supply case ID and age range, review all answers/duration, correct errors and optionally upload an image.
6. Check confirmation and choose **Confirm & Continue**.
7. Use Read Aloud, pause/resume/stop/replay; open the saved audit.

HTTPS or localhost is required for browser microphone access. Use a supported modern browser and fictional data. For reproducible no-microphone QA, run `scripts/make_voice_fixture.ps1` and open `/tests/voice-smoke.html` on Vite's development server; delete its generated fixture afterward.

## 12. Test results

- Baseline before changes: **198 backend / 40 frontend tests passed**.
- Final: **236 backend / 51 frontend tests passed**; Vite production build passed.
- Two existing upstream TestClient deprecation warnings remain.
- All eight protected Phase 5 service/config SHA256 hashes match `docs/phase5-safety-baseline.json`.
- Added tests cover valid STT contracts, no guessed continuation, nullable candidates, negation/ambiguity/malformed output, exact-answer confirmation binding, corrected symptoms, typed/voice parity, image gate and human-review/non-downgrade behavior, audit provenance, no raw audio persistence, session expiry, provider failure, recording cleanup/limits, exact TTS input and failure fallback.
- Actual local Whisper correctly transcribed the synthetic English fixture: “I have swelling. I have redness. For three days. I do not have fever.”
- Browser synthetic MediaStream ran through real AudioWorklet capture, manual/automatic stop, upload, real Whisper, transcript edit, extraction, structured correction, confirmation, priority referral and saved audit. Correcting bleeding to Yes preserved priority with human review for missing answers.
- Saved case `f6d256f0-46a0-4075-aec6-547b5f2a62c5` verified VOICE/SUCCESS/en/INCOMPLETE/confirmed, both correction flags true, and mock false.
- Browser verified explicit TTS start/completion/replay/pause/resume/stop with written result retained. Desktop dark layout and narrow mobile layout checked; content width equaled viewport width with no horizontal overflow.
- A backend reload deliberately invalidated an in-progress voice session; UI showed the retry/typed fallback rather than continuing unconfirmed.

## 13. Languages actually tested

Synthetic English speech through real Whisper and browser processing; English and limited Romanized Hinglish text extraction fixtures. No live human Indian-accented English, Hinglish/Hindi or other Indian-language accuracy study was performed. Hindi-script extraction is not implemented. Interface hints indicate intended/experimental input, not a validated language claim.

## 14. Privacy limitations

No raw audio/transcript is persisted or logged by ClinSure; no external STT provider receives audio. The browser holds recording/transcript in memory temporarily for retry/review. Server sessions hold only transcript hashes, candidates and metadata. Synthetic QA WAV was a generated development artifact, not a patient recording, and was deleted after verification. OS paging/crash dumps and deployment body logging are not controlled or certified by this prototype. Browser/OS TTS may use network speech services. Use fictional data; this is not privacy/compliance-certified storage.

## 15. Low-connectivity limitations

Maximum audio 30 seconds / 960,044 bytes, mono 16-kHz PCM16 WAV. PCM avoids codec installation but is uncompressed. No resumable upload, background sync, offline PWA or guaranteed mobile-network operation. Browser request deadline is 100 seconds; local model deadline is 90 seconds. Retry and typed fallback are available. “Offline local inference” refers to the cached worker, not to the entire application or browser TTS.

## 16. Telephony / IVR status

Future only: authenticated telephony transport -> normalized audio -> same STT/extraction -> explicit spoken confirmation -> same structured screening pipeline -> exact-message telephony TTS. No number purchased, telephony credentials requested, SDK wired, call made or production IVR deployment claimed.

## 17. Known limitations

Physical microphone permissions/hardware and acoustic playback quality require manual device checks. Whisper may mishear/hallucinate; the tiny model is a prototype tradeoff. Lexical extraction intentionally has narrow coverage, requiring manual correction. No Hindi-script understanding, translation or clinical validation. Sessions are single-process and memory-only. Production needs authenticated session binding, rate limiting, deployment privacy review, broader accessibility/device testing and clinically approved workflows. In-flight STT may finish after the browser abandons a request, bounded by worker timeout; discarded results never enter screening automatically.

## 18. Shared deterministic engine confirmed

Identical structured typed/voice inputs yield identical referral, message, reasons and safety output. The eight protected Phase 5 files are byte-for-byte unchanged. Images cannot bypass the original quality gate or reduce questionnaire urgency.

## 19. No autonomous medical decision additions

No autonomous diagnosis, treatment, medication recommendation, generated referral text or voice-specific medical rule was added. Only the existing deterministic screening/referral engine produces medical-facing categories/messages. Phase 7 scope ends here.
