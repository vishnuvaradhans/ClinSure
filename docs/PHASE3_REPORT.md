# ClinSure Phase 3 completion report

Phase 3 — Image Upload + Image Quality Checker. Completed 2026-09-19.

## Files created and modified / final structure

`+` created in Phase 3; `*` modified. Unmarked files are preserved. Generated dependencies, logs, caches and build output are omitted. Python package `__init__.py` files remain in every app directory.

```text
ClinSure/
├── .gitignore *
├── README.md *
├── PROJECT_CONTEXT.md *
├── docs/
│   └── PHASE3_REPORT.md +
├── backend/
│   ├── requirements.txt *
│   ├── requirements-dev.txt
│   ├── app/
│   │   ├── main.py *
│   │   ├── config/
│   │   │   ├── settings.py
│   │   │   └── image_quality.py +
│   │   ├── models/
│   │   │   ├── screening.py *
│   │   │   └── image_quality.py +
│   │   ├── routes/api.py *
│   │   └── services/
│   │       ├── screening.py *
│   │       ├── screening_input.py +
│   │       ├── triage_engine.py
│   │       └── image_quality.py +
│   └── tests/
│       ├── __init__.py +
│       ├── test_api.py
│       ├── test_triage.py
│       ├── image_samples.py +
│       ├── test_image_quality.py +
│       ├── test_image_api.py +
│       └── generated/ (ignored, synthetic non-medical test images)
└── frontend/
    ├── .env.example
    ├── index.html *
    ├── package.json
    ├── package-lock.json
    ├── vite.config.js
    └── src/
        ├── App.jsx
        ├── main.jsx
        ├── styles.css
        ├── components/
        │   ├── ModuleCard.jsx
        │   ├── SystemStatus.jsx
        │   ├── ScreeningResult.jsx *
        │   ├── ImageUpload.jsx +
        │   └── ImageQualityFeedback.jsx +
        ├── pages/
        │   ├── Dashboard.jsx *
        │   ├── Questionnaire.jsx *
        │   └── questionnaire.css *
        └── services/
            ├── api.js *
            └── api.test.js *
```

## Quality checks and configuration

`backend/app/config/image_quality.py` centralizes engineering thresholds and limits. These are not clinically validated.

| Check | Default |
| --- | --- |
| Blur | Laplacian variance below 100 fails |
| Brightness | Grayscale mean below 40 or above 215 fails |
| Resolution | Either original dimension below 256px fails |
| Contrast | Grayscale standard deviation below 20 fails |
| Decode/integrity | Pillow verifies bounded content, OpenCV decodes JPEG/PNG |
| Max image file | 5 MiB |
| Max decoded size | 12 million pixels; 6,000px per side |
| Analysis scale | Downsample maximum side to 1,024px |
| Max request body | 5 MiB + 64 KiB including multipart overhead |
| Questionnaire part | 32 KiB |

Alpha composites onto white; 16-bit PNG normalizes to eight-bit. Image type must match decoded format. Files are never executed or permanently stored. Parser temporary spools close after use; image processing runs in memory on a worker thread.

## API changes

`GET /` and `GET /api/health` are unchanged. `POST /api/screening` accepts the existing JSON request and, additionally, multipart with a `questionnaire` JSON string and `image` file. OpenAPI lists both options. Multipart requires exactly one file and one text field; JSON remains the no-image path.

`image_quality` is now a nullable typed object and status gains `image_retake_required`. Existing result fields, questionnaire validation, and triage rules are preserved. Invalid file/type/size/decoding returns 400/413/415/422 as documented in README. Poor quality of an otherwise valid image returns HTTP 200 with a retake result.

The quality gate returns immediately on failure before any downstream stage. Passing images proceed only to existing questionnaire triage. There is no AI/model call, confidence, or image meaning. Retake results contain no referral and are not symptom assessments; the UI offers image replacement or questionnaire-only submission.

## Actual synthetic pass response

The following response was captured from the running API using a checkerboard engineering fixture and a fictional questionnaire. The fixture is not medical evidence.

```json
{
  "case_id": "628ddd7f-f4c9-4a30-bf5a-a85f6fae891c",
  "status": "completed",
  "referral_level": "CLINICAL_REVIEW",
  "human_review_required": false,
  "reason_codes": [
    "SWELLING_PRESENT",
    "FEVER_PRESENT"
  ],
  "message": "A healthcare professional should review this case.",
  "image_quality": {
    "usable": true,
    "blur_score": 3285.33,
    "blurry": false,
    "brightness_score": 125.0,
    "contrast_score": 55.0,
    "width": 512,
    "height": 512,
    "issues": []
  },
  "model_confidence": null,
  "model_outputs": null,
  "created_at": "2026-09-19T16:11:17.791221Z"
}
```

## Actual synthetic fail response

Same fictional questionnaire, with a uniform dark engineering fixture:

```json
{
  "case_id": "556b5df7-116f-4924-b339-e488223e1f5a",
  "status": "image_retake_required",
  "referral_level": null,
  "human_review_required": false,
  "reason_codes": [
    "IMAGE_TOO_BLURRY",
    "IMAGE_TOO_DARK",
    "IMAGE_LOW_CONTRAST"
  ],
  "message": "The uploaded image did not pass the image quality check. Please upload a clearer image. Image quality does not assess symptom urgency; you can remove the image to submit the questionnaire alone.",
  "image_quality": {
    "usable": false,
    "blur_score": 0.0,
    "blurry": true,
    "brightness_score": 8.0,
    "contrast_score": 0.0,
    "width": 512,
    "height": 512,
    "issues": [
      "IMAGE_TOO_BLURRY",
      "IMAGE_TOO_DARK",
      "IMAGE_LOW_CONTRAST"
    ]
  },
  "model_confidence": null,
  "model_outputs": null,
  "created_at": "2026-09-19T16:11:18.022369Z"
}
```

## Verification

* 74 backend tests passed, preserving all previous tests.
* 16 frontend service tests passed.
* Production Vite build passed.
* PNG/JPEG decode, blur, brightness extremes, resolution boundary, contrast, corruption/truncation, spoofed MIME, alpha handling, size/dimension/body limits, chunked requests, and OpenAPI tested.
* Early-return test spies on downstream triage and confirms it is not called for unusable images; outputs/confidence remain null. No fake AI stage was created for this test.
* Browser verified image selection/preview, replacement/removal, clear-image pass, dark-image retake feedback, corrupt-preview rejection, retained answers, and questionnaire-only referral fallback.
* Desktop and 390px mobile upload/results inspected. Both development servers run successfully.
* Two existing upstream backend test-client deprecation warnings remain; no test failures.

## Run commands

From the project root, using the existing virtual environment:

```powershell
cd backend
..\.venv\Scripts\python -m pip install -r requirements-dev.txt
..\.venv\Scripts\python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

In a separate terminal from the project root:

```powershell
cd frontend
npm ci
npm run dev
```

Test from backend: `..\.venv\Scripts\python -m pytest -q`. Test/build from frontend: `npm test` and `npm run build`.

Dashboard: http://127.0.0.1:5173. API docs: http://localhost:8000/docs. Full clean-install instructions are in README.

## Scope boundary

No Phase 4+ functionality was implemented: no Hugging Face/model inference, disease/wound/lesion classification, diagnosis, AI confidence, uncertainty scoring, contradiction detection, multimodal fusion, LLM decisions, voice/TTS, or doctor dashboard. Stop after Phase 3.
