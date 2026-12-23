# ClinSure Phase 4 handoff

Completed 2026-09-20. Phase 1-3 functionality is preserved. Development stops at Phase 4.

## Files created

- `backend/.env.example`
- `backend/requirements-model.txt`
- `backend/app/config/image_model.py`
- `backend/app/models/image_model.py`
- `backend/app/services/image_model.py`
- `backend/app/services/local_model_worker.py`
- `backend/app/services/screening_stream.py`
- `backend/scripts/download_model.py`
- `backend/tests/conftest.py`
- `backend/tests/test_image_model.py`
- `frontend/src/components/AIAnalysis.jsx`
- `docs/examples/phase4-local-success.json`
- `docs/examples/phase4-missing-token.json`
- `docs/PHASE4_REPORT.md`

## Files modified

- `README.md`
- `PROJECT_CONTEXT.md`
- `backend/requirements.txt`
- `backend/requirements-dev.txt`
- `backend/app/main.py`
- `backend/app/models/screening.py`
- `backend/app/routes/api.py`
- `backend/app/services/screening.py`
- `backend/tests/test_image_api.py`
- `frontend/src/components/ScreeningResult.jsx`
- `frontend/src/components/ImageQualityFeedback.jsx`
- `frontend/src/components/ImageUpload.jsx`
- `frontend/src/pages/Dashboard.jsx`
- `frontend/src/pages/Questionnaire.jsx`
- `frontend/src/pages/questionnaire.css`
- `frontend/src/services/api.js`
- `frontend/src/services/api.test.js`

`backend/app/services/triage_engine.py` and the existing quality algorithm/thresholds are unchanged. The prior image-success test now expects a typed disabled-model result instead of an unused null slot. Earlier questionnaire-only and retake contracts retain null model fields.

## Final folder structure

Generated build output, installed dependencies, caches, runtime logs and synthetic fixture output are omitted. All source/configuration files are listed.

```text
ClinSure/
  backend/
    app/
      config/
        __init__.py
        image_model.py
        image_quality.py
        settings.py
      models/
        __init__.py
        image_model.py
        image_quality.py
        screening.py
      routes/
        __init__.py
        api.py
      services/
        __init__.py
        image_model.py
        image_quality.py
        local_model_worker.py
        screening.py
        screening_input.py
        screening_stream.py
        triage_engine.py
      __init__.py
      main.py
    scripts/
      download_model.py
    tests/
      __init__.py
      conftest.py
      image_samples.py
      test_api.py
      test_image_api.py
      test_image_model.py
      test_image_quality.py
      test_triage.py
    .env.example
    requirements-dev.txt
    requirements-model.txt
    requirements.txt
  docs/
    examples/
      phase4-local-success.json
      phase4-missing-token.json
    PHASE3_REPORT.md
    PHASE4_REPORT.md
  frontend/
    src/
      components/
        AIAnalysis.jsx
        ImageQualityFeedback.jsx
        ImageUpload.jsx
        ModuleCard.jsx
        ScreeningResult.jsx
        SystemStatus.jsx
      pages/
        Dashboard.jsx
        Questionnaire.jsx
        questionnaire.css
      services/
        api.js
        api.test.js
      App.jsx
      main.jsx
      styles.css
    .env.example
    index.html
    package-lock.json
    package.json
    vite.config.js
  .gitignore
  PROJECT_CONTEXT.md
  README.md
```

## Exact pretrained model

`gianlab/swin-tiny-patch4-window7-224-finetuned-skin-cancer`

Pinned revision: `3b408dc64c66e7a39c86b87d2283146821a8be28`.

[Model source](https://huggingface.co/gianlab/swin-tiny-patch4-window7-224-finetuned-skin-cancer). This is a pretrained Swin Tiny lesion classifier. The README documents seven classes, HAM10000 provenance, dermoscopic scope, smartphone mismatch and lack of ClinSure clinical validation. General wound assessment is unsupported. No training was performed.

Real local inference is installed and verified with Torch 2.10.0 / Transformers 4.57.6. Model downloads are explicit and inference runs offline. The hosted adapter needs a compatible deployed endpoint; no paid endpoint was created or live-tested. Mock mode is explicitly labeled fake and never substitutes silently for failures.

## Input and output

Input: a JPEG/PNG upload, at most 5 MiB, passing the existing size/decode/usability gates. The service re-encodes decoded pixels as metadata-free PNG. Local preprocessing uses the checkpoint's RGB 224x224 resize/normalization; inference returns softmax scores.

Output: typed model identity/revision, mode, mock flag, top internal label, uninterpreted confidence score, multiple `{label, score}` entries, success flag, error and model-specific reason codes. Generated prose is rejected. Known labels and finite bounded numeric scores are enforced. The shared screening result stores this in `model_outputs` and mirrors the score in `model_confidence`.

On failure, prediction/confidence are null, predictions empty, and a machine-readable error is supplied. On quality rejection, the service returns before any model adapter is invoked; both model fields remain null. Questionnaire-only JSON stays unchanged.

## API and environment configuration

The existing `POST /api/screening` accepts questionnaire JSON or multipart (`questionnaire` JSON text plus `image`). Default responses remain JSON. Image UI requests can opt into backend-generated NDJSON progress via `Accept: application/x-ndjson`; the final event contains the same screening envelope. Progress never substitutes for a result, and no model stage is emitted after failed quality.

Settings are in [backend/.env.example](../backend/.env.example): enable flag, mode, checkpoint ID/revision, HTTPS endpoint, server-side token, timeout (default 45 seconds), retries (default zero). Templates are not loaded automatically. Use shell environment variables before starting Uvicorn. Defaults disable inference; no secrets are hardcoded.

From `backend` in the activated environment, real local setup:

```powershell
python -m pip install -r requirements-model.txt
python -m scripts.download_model
$env:ENABLE_IMAGE_MODEL="true"
$env:MODEL_MODE="local"
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

For fake demo mode use `MODEL_MODE=mock`; only base dependencies are needed. For hosted mode use `MODEL_MODE=huggingface` plus your deployment URL/token. Restart the backend when changing server environment. See [README](../README.md) for complete setup, modes, limits, data handling and failure codes.

The final running preview uses real local mode at http://127.0.0.1:5173/ with backend http://127.0.0.1:8000/. That process-level setting does not change the safe disabled default for future starts.

## Example successful inference response

This is an actual live local API response from a synthetic checkerboard. It verifies execution only. A non-medical checkerboard can receive a confident score: the result is not clinical evidence, a calibrated probability or reassurance.

```json
{
  "case_id": "e1276f3e-6bbe-461e-8a83-579f9fb2b39e",
  "status": "completed",
  "referral_level": "SELF_CARE",
  "human_review_required": false,
  "reason_codes": [
    "NO_RULE_TRIGGERS"
  ],
  "message": "No high-priority signal was identified by these prototype rules from the structured answers. This does not rule out a serious problem. Monitor your symptoms and seek medical help if they persist or worsen.",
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
  "model_confidence": 0.6541870832443237,
  "model_outputs": {
    "model_name": "gianlab/swin-tiny-patch4-window7-224-finetuned-skin-cancer",
    "model_revision": "3b408dc64c66e7a39c86b87d2283146821a8be28",
    "mode": "local",
    "is_mock": false,
    "top_prediction": "Melanocytic-nevi",
    "confidence": 0.6541870832443237,
    "predictions": [
      {
        "label": "Melanocytic-nevi",
        "score": 0.6541870832443237
      },
      {
        "label": "Melanoma",
        "score": 0.11770252883434296
      },
      {
        "label": "Basal-cell-carcinoma",
        "score": 0.07452010363340378
      },
      {
        "label": "Actinic-keratoses",
        "score": 0.04116493836045265
      },
      {
        "label": "Benign-keratosis-like-lesions",
        "score": 0.03927992656826973
      },
      {
        "label": "Vascular-lesions",
        "score": 0.038000043481588364
      },
      {
        "label": "Dermatofibroma",
        "score": 0.035145364701747894
      }
    ],
    "inference_success": true,
    "error": null,
    "reason_codes": [
      "MODEL_SUCCESS"
    ]
  },
  "created_at": "2026-09-20T07:49:54.751658Z"
}
```

## Example failure response

Missing hosted token, generated through the real screening service using the same synthetic fixture. The questionnaire referral remains available and unchanged.

```json
{
  "case_id": "d8e61c94-88aa-4374-bc44-9992016b1f89",
  "status": "completed",
  "referral_level": "SELF_CARE",
  "human_review_required": false,
  "reason_codes": [
    "NO_RULE_TRIGGERS"
  ],
  "message": "No high-priority signal was identified by these prototype rules from the structured answers. This does not rule out a serious problem. Monitor your symptoms and seek medical help if they persist or worsen.",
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
  "model_outputs": {
    "model_name": "gianlab/swin-tiny-patch4-window7-224-finetuned-skin-cancer",
    "model_revision": "3b408dc64c66e7a39c86b87d2283146821a8be28",
    "mode": "huggingface",
    "is_mock": false,
    "top_prediction": null,
    "confidence": null,
    "predictions": [],
    "inference_success": false,
    "error": "MODEL_TOKEN_MISSING",
    "reason_codes": [
      "MODEL_TOKEN_MISSING"
    ]
  },
  "created_at": "2026-09-20T07:49:54.776935Z"
}
```

## Verification results

- Backend: **117 passed**, including all earlier-phase scenarios and 43 new model/progress tests. Two existing upstream TestClient deprecation warnings, no failures.
- Frontend: **23 passed**, including stream chunk boundaries, gate ordering, truncated/error streams, model failures, malformed scores and explicit mock identity.
- Production build: **passed**. `python -m pip check`: **passed**.
- Real pinned CPU inference: **passed** through service, live multipart API and browser; all seven scores returned. Initial cold execution took about 15 seconds; subsequent process runs about 5-6 seconds on this machine. Timing is not a performance guarantee.
- Browser: quality-checking then real analyzing stage, neutral output card, collapsed medical labels, expanded developer scores, dark-image retake with no AI card, retained answers, fake-demo badge, missing-token failure with referral preserved, and 390px mobile layout verified. No horizontal overflow in the expanded score table.
- External HTTP calls are mocked in tests. Hosted live inference was not available, so no claim of live endpoint verification is made.

## Referral independence and stopping point

**AI output does not alter questionnaire referral level, reasons, message or human-review flag.** Low model scores and model failures do not escalate cases in Phase 4. Existing missing-questionnaire-data handling remains intact. The unchanged Phase 3 retake gate remains terminal for rejected images.

No confidence threshold, uncertainty engine, contradiction detector, image/questionnaire comparison, multimodal fusion, unified referral, AI-driven escalation, review queue, audit dashboard, follow-up or voice features were implemented. Phase 5 is not started.
