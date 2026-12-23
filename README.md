# ClinSure

**Get the right next step, safely.** ClinSure is a hackathon demonstration of symptom screening and referral guidance. People can enter answers by typing or reviewed voice input, optionally submit a supported skin-lesion image for quality checks, and view a predefined next-step message with reasons.

> ClinSure does not diagnose or rule out illness. Its example screening rules and image model are not clinically validated. Use fictional information in this demo. For health concerns, contact a qualified healthcare professional.

## What it demonstrates

- A structured symptom questionnaire with fixed, explainable referral rules.
- Optional JPEG/PNG image upload with a quality gate. An image rejected at that gate stops before model analysis.
- Optional local image-model signals. The signal cannot reduce the questionnaire's urgency; unsupported image domains can require human review.
- Voice recording with transcript review, editable answers and explicit confirmation before screening. Voice currently supports a narrow vocabulary; see [voice limitations](#voice-input).
- Fixed English, Tamil and Hindi interface translations, dark mode, and optional browser read-aloud of the displayed referral.
- A local demo follow-up tracker and audit details. The tracker does not contact a clinician or book care.

## How it works

```mermaid
flowchart LR
    A[Symptoms] --> B[Optional photo]
    B --> C[Safety checks]
    C --> D[Fixed referral guidance]
    D --> E[Demo follow-up]
    A -. optional .-> V[Record voice]
    V --> R[Review and confirm answers]
    R --> C
```

Typed and confirmed voice answers use the same screening flow. Referral codes and safety decisions are produced by the backend. Localization changes displayed wording only; it does not change request data or decision rules.

## Run locally (Windows PowerShell)

Requirements: Python 3.11+ and Node.js 20.19+ or 22.12+. From the project folder, create the environment and install dependencies:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements-dev.txt
.\.venv\Scripts\python.exe -m pip install -r backend/requirements-model.txt
Set-Location frontend
npm ci
Set-Location ..
```

The image-model and voice dependencies are optional if you only want to try typed questionnaire screening. They can take time and disk space to install. For local model use, download the pinned model weights separately as described under [Optional model setup](#optional-model-setup).

Start the backend in one terminal from the project folder:

```powershell
$env:ENABLE_IMAGE_MODEL='true'
$env:MODEL_MODE='local'
$env:STT_MODE='local'
$env:SYMPTOM_EXTRACTION_MODE='rules'
$env:TTS_MODE='browser'
.\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

Start the frontend in a second terminal:

```powershell
Set-Location frontend
npm run dev
```

Open **http://127.0.0.1:5173/**. The backend listens on loopback at port 8000. To run questionnaire-only, set `ENABLE_IMAGE_MODEL=false` and `STT_MODE=disabled` before starting the backend. In Bash or macOS/Linux, use `.venv/bin/python` and the shell's environment-variable syntax.

## Optional model setup

The backend defaults and environment options are documented in [`backend/.env.example`](backend/.env.example). It is a reference file; the backend does not automatically load it. Set environment variables in the server terminal. Never place secrets in variables prefixed with `VITE_`.

To download the pinned local models, run from the `backend` directory:

```powershell
..\.venv\Scripts\python.exe -m scripts.download_model
..\.venv\Scripts\python.exe -m scripts.download_voice_model
```

### SkinTag SigLIP

Use [skintaglabs/siglip-skin-lesion-classifier](https://huggingface.co/skintaglabs/siglip-skin-lesion-classifier) v1. The downloader caches the 3.5 GB checkpoint and processor metadata. Run the smoke test from backend.

~~~powershell
..\.venv\Scripts\python.exe -m scripts.smoke_test_skintag
~~~

Set MODEL_DEVICE to auto, cpu, cuda or mps and optionally set MODEL_CACHE_DIR to the same absolute directory for setup and serving. Only CPU was exercised. See [migration notes](docs/SKINTAG_MIGRATION.md) for checkpoint revisions, limitations and regression checks.

## Voice input

Select Use Voice, optionally listen to the questions, record short statements, and review the transcript. Extract answers, correct each field, select Review answers and explicitly confirm before continuing. Manual entry uses the same form and review step. Unknown symptoms remain unknown. Speech extraction covers limited English, Hindi, Tamil, Hinglish and Tanglish patterns. Additional context is entered in the shared form. Browser voices depend on device availability.

## Tests and production build

From the project folder:

```powershell
.\.venv\Scripts\python.exe -m pytest backend/tests -q
Set-Location frontend
npm test
npm run build
```

The production frontend is written to `frontend/dist`. For a local preview, run `npm run preview` from `frontend`; the backend API must still be running.

## Privacy and demo boundaries

Run locally on loopback and use fictional data. ClinSure has no login or role-based access. Local SQLite records and follow-up notes are not encrypted at rest. The app does not intentionally retain raw image uploads, recordings or transcripts, but saved derived screening details and notes should still be treated as sensitive. If hosted image inference is configured, approved images are sent to that provider under its data policy. Browser speech voices may also use operating-system or network services.

The follow-up tracker is a demonstration workflow. A “reviewed” or “referred” status is not evidence that a clinician saw the case, that an appointment was made, or that care occurred. The rules are engineering examples and have not been clinically validated.

## Project guides

- [Judge preparation and project explanation](docs/CLINSURE_EXPLAINED_AND_JUDGE_PREP.txt)
- [Demo guide](docs/DEMO_GUIDE.md)
- [Judge FAQ](docs/JUDGE_FAQ.md)
- [UI localization handoff](docs/UI_LOCALIZATION_REPORT.md)
- [Project context](PROJECT_CONTEXT.md)