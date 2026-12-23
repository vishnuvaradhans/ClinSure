# ClinSure judge FAQ

**What problem does it solve?**
It demonstrates an understandable path from structured symptoms and optional image signals to a cautious referral, a decision explanation and a trackable human next step, including reviewed voice input.

**Does it diagnose disease or prescribe treatment?**
No. It produces prototype referral categories, not diagnoses or medicines. The rules are not clinically validated and no category rules out serious illness.

**What is the central safety idea?**
AI cannot downgrade questionnaire urgency. Missing or unsupported information adds caution. Backend deterministic rules make the final decision; the UI presents it.

**What AI is actually running?**
The local image adapter uses a pinned Swin Tiny checkpoint fine-tuned on HAM10000 dermoscopic research images. Local speech uses pinned Whisper tiny. Both were exercised with synthetic fixtures. Mock adapters are explicit and labeled; they never silently replace failed local inference. See the README's primary model-card links and revisions.

**Are the scores disease probabilities?**
No. They are uncalibrated classifier signals. The system has no prospective clinical performance evidence. A high score cannot establish a correct diagnosis or safe referral.

**Why does a clear image still require human review?**
Sharpness, brightness and contrast do not verify dermoscopic capture or medical relevance. The app cannot verify model-domain suitability. All uploaded image cases therefore retain domain uncertainty.

**Does it detect symptom/image contradictions?**
There is a typed compatibility assessment and conservative escalation, but no clinically validated mapping between the questionnaire and model classes. Unsupported comparisons are explicitly unavailable. We do not claim clinical contradiction detection.

**What happens to a bad image?**
The image gate returns a terminal retake result, without model inference or final referral. Quality is not symptom urgency; the user can remove the image and submit symptoms alone.

**Can AI override a concerning questionnaire answer?**
It cannot lower urgency. For example, the prototype priority signal from bleeding remains priority regardless of image output. Automated tests cover non-downgrade and zero model calls after quality rejection.

**How does voice remain safe?**
The transcript is editable. A constrained extractor proposes fields; ambiguity stays Unknown. A person must review and confirm exact answers before the same backend screening engine accepts voice input. STT can be wrong; confirmation is essential and not a guarantee of medical correctness.

**Which languages are supported?**
The UI offers English, Hindi, Tamil, Tanglish and automatic/mixed-language recognition, but extraction has only a narrow English/Tamil/Tanglish/Romanized Hinglish vocabulary. Accent, Hindi and noisy-field performance are not validated. Broader multilingual support is future work.

**What is TRANSCRIPT_UNCLEAR?**
A speech-input failure: no reliable usable transcript, including near-silent recordings. It is not a medical result. Local playback and microphone signal feedback help the user retry or choose typed input. The code alone does not identify a hardware fault.

**Does read-aloud generate new medical advice?**
No. It speaks the exact existing backend message on an explicit click. Written text remains if the browser voice is unavailable. Some browser/OS voices may use network services.

**Does this work offline?**
Cached local model workers can infer without internet, and fonts are local system fonts. The browser still needs its running backend; this is not a fully offline mobile app or an edge deployment. Initial installation/model downloads need connectivity; hosted image mode and some browser voices need a network.

**What is stored?**
Minimal decision summaries, derived findings/model signals, immutable audit metadata, separate follow-up state/notes and metadata-only voice attempts in local SQLite. Raw images/audio/transcripts and patient IDs/descriptions/age are not intentionally persisted. Derived data can still be sensitive if someone enters real cases.

**Is it secure or healthcare compliant?**
It is a local hackathon prototype with bounded inputs, server-side validation, explicit origins, no embedded credentials, sanitized errors and parameterized storage. It has no production authentication, encryption at rest, regulatory certification or completed penetration test. CORS is not authentication. Use fictional data only.

**Is audit immutable?**
SQLite triggers prevent application-level updates/deletes of decision snapshots. This is not cryptographic tamper evidence or protection from database administrators. Follow-up revisions are separate and never rewrite original referrals.

**Does closing follow-up mean treatment occurred?**
No. It records only a mock workflow status. No hospital connection, clinician notification, appointment or external referral is sent.

**What was tested?**
244 backend and 59 frontend tests passed, along with production build and dependency consistency checks. Real cached image/STT integration used synthetic fixtures; browser checks cover typed input, results, audit/follow-up, voice and responsive layouts. These checks do not establish clinical accuracy, physical microphone reliability or broad browser/device compatibility. See the final report for exact evidence.

**What remains before real deployment?**
Clinician-designed pathways, prospective validation, calibration and skin-tone/domain studies, field speech testing, authentication, security/privacy/retention review and real healthcare integrations. Phase 8 completes the hackathon scope, not those production requirements.
