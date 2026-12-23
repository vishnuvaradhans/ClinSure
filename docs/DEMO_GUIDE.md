# ClinSure demo guide — 4 minutes 30 seconds

Use fictional cases only. Rehearse with the same machine and provider mode. This demonstrates software safety behavior, not clinical performance.

## Before presenting

Follow README installation, explicit weight downloads and server commands. Check the dashboard says System ready. Run `scripts.prepare_demo --mode local --voice-audio ../frontend/tests/synthetic-voice.wav` from backend after generating the synthetic voice fixture. This creates C/E/F plus the five base cases without deleting existing work. Open the tracker and locate Routine referral, Image quality retake, C, Uncertain demo image signal and E. Keep the API and frontend running. Do not reset the database just to present.

Use `backend/tests/generated/synthetic-dark.png` and `synthetic-clear.png` after `python -m tests.image_samples`. Neither is a medical image. For a deterministic offline rehearsal, explicitly use mock preparation and mock server configuration; announce that these are fake signals. Local mode requires cached weights but no internet for inference. A real failure must be shown as a failure, never hidden by a mock.

## Exact eight-step sequence

| Time | Action | Say / verify |
|---|---|---|
| 0:00–0:25 | Show dashboard and three entry actions | “ClinSure supports screening and referrals. It does not diagnose. AI may add caution; deterministic rules decide.” |
| 0:25–1:05 | Start Screening: fictional ID, adult age range, duration 1, pain Yes and every other answer No; select Review answers and submit without image | Routine referral. Image and AI stages say skipped. Readable reasons explain the rule. |
| 1:05–1:30 | Open the seeded Image quality retake case; expand its audit | Rejected image stops the pipeline. AI skipped and no final referral. Explain that removing the image allows questionnaire-only screening. If time permits, reproduce with the dark fixture. |
| 1:30–2:00 | Open C · Quality-approved image | Real configured inference succeeded on a synthetic engineering image. Scores are not disease probabilities. Domain remains unverified, so human review is required. |
| 2:00–2:25 | Open Uncertain demo image signal | Clearly point out MOCK. Show uncertainty reasons and human escalation. Do not present this fixture as real model output. |
| 2:25–2:50 | Open E · Priority preserved with image signal; expand safety details | Questionnaire bleeding signal remains Priority. A lower-looking image label cannot reduce urgency. |
| 2:50–3:50 | Use Voice: record “I have swelling. I have redness. For three days. I do not have fever.” Stop, listen, submit, inspect transcript, extract, correct fields, choose Review answers and confirm | Leave unmentioned facts Unknown; enter fictional ID and age. Confirm only after reviewing. Submit through the shared safety engine. Click Read Aloud; it reads the exact written referral. |
| 3:50–4:30 | Open that case's audit and follow-up; set Reviewed with “Fictional demo; no clinician action” and save | Voice confirmation metadata and reasons are retained; original referral is unchanged. Follow-up is a mock workflow. End with “Prototype complete; clinical validation and production integrations are future work.” |

If local speech takes longer, use the precomputed F case and explain it is synthetic speech with scripted confirmation. Do not imply a fresh recording succeeded. Keep the live microphone demonstration separate from this engineering fallback.

## Failure rehearsal

- Backend unavailable: dashboard/error says unavailable. Restart API and explicitly retry; no invented referral.
- Dark/blurred/oversized image: retake or bounded validation error; remove/change the image.
- Image model unavailable/timeout: show its safe failure and human-review reasoning; priority stays priority.
- `TRANSCRIPT_UNCLEAR`: use local playback and signal indicator, check microphone, retry or use questionnaire. Never guess missing words.
- Microphone denied: switch to typed input; no repeated permission loop.
- TTS unavailable: read the visible message; it stays unchanged.
- Missing case or database failure: use clear retry/status feedback; do not claim a case was saved.

## Reset / cleanup

Use the README's explicit archive-and-reseed command only with a dedicated demo database and stopped backend. It archives the existing recognized database; unrelated files are refused. Generated synthetic voice/image fixtures are disposable and ignored. Do not delete user recordings or unrelated files. Closing the browser releases recording resources; raw recordings/transcripts are not stored by ClinSure.
