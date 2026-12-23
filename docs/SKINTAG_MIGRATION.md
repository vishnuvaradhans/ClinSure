# ClinSure migration and operating notes

ClinSure is a software demonstration for fictional cases. It is not clinically validated and cannot diagnose or rule out illness.

## Image implementation

The [SkinTag v1 checkpoint](https://huggingface.co/skintaglabs/siglip-skin-lesion-classifier/tree/c0b8cb4bc35f4f353c3c231f4b25b8af86590912) is skintaglabs/siglip-skin-lesion-classifier at c0b8cb4bc35f4f353c3c231f4b25b8af86590912 (MIT fine-tuning). Its Google SigLIP SO400M patch14 384 backbone uses Apache 2.0. Base configuration and processor revision is 9fdffc58afc957d1a03a25b10dba0329ab15c2a3. See the [upstream implementation](https://github.com/skintaglabs/main/blob/main/src/model/deep_classifier.py).

Use the [Windows setup and startup commands](../README.md). Run scripts.download_model once from backend. It checks the default model_state.pt SHA-256 and reuses the Hugging Face cache. HUGGINGFACE_MODEL_ID and HUGGINGFACE_MODEL_REVISION select a compatible checkpoint. Overrides are unverified. MODEL_CACHE_DIR overrides the default cache. The isolated worker runs offline and reloads weights per request. MODEL_DEVICE=auto chooses CUDA, MPS, then CPU. Explicit unavailable devices fail closed. CPU cold startup exceeded the previous 45 seconds here, so the default worker limit is 150 seconds and the browser image request limit is 170 seconds. A timeout or worker failure yields visible unavailable inference and review.

Pillow converts decoded pixels to RGB. The pinned processor resizes bicubically to 384 by 384, rescales by 1/255 and normalizes each channel with mean and standard deviation 0.5. The memory-mapped full checkpoint is loaded strictly with weights_only. The pooled vision embedding goes through a 256-unit linear layer, batch normalization, ReLU, dropout in evaluation mode and two logits. Softmax yields Benign and Malignant scores in that order before ranking. No text prompts, pickle classifiers or second backbone download. The internal ImageModelResult stores both ranked scores, revision, status and errors. Raw logits remain ephemeral.

The model card lists dermoscopic, clinical and smartphone lesion datasets. Arbitrary phone photos and general wounds remain unverified. Never infer a diagnosis or calibrated disease risk from either score. Hosted mode requires an explicitly configured compatible endpoint returning both labels with finite scores summing to one within 1e-6 for rounding. No public hosted service was verified.

## Safety and records

Invalid uploads are rejected and poor image quality stops processing with a retake request. Accepted images pass through inference, output validation, symptom baseline, uncertainty and compatibility assessment. Existing 0.80 top-score and 0.20 margin checks remain engineering flags for continuity only. For two normalized scores, margin equals twice the top score minus one. These checks are dependent and cannot establish suitability or reduce urgency. Domain uncertainty always requests review. Neither class measures reported symptoms, so compatibility remains unavailable. No clinical contradiction mapping was invented. The referral engine preserves priority and predefined messages. Review flags do not contact a clinician.

The existing version 1 audit stores the result with model identity, quality, predictions, safety reasons, compatibility, referral and TYPED or VOICE metadata including extraction and confirmation. The lesion-binary-v1 policy tag selects updated domain wording while phase5-v1 reconstructs original audit wording. Follow-up remains separately editable. No schema migration, raw media, transcript or new free-text context storage is needed.

## Screening

Both modes use frontend/src/services/questionnaire.js for questions, branches and normalization, and SymptomFlags plus ScreeningRequest for backend validation. All eleven baseline fields remain explicit. Unanswered fields block manual submission until reviewed. Unknown is null. Onset, body area, previous episodes, prior care, severity, follow-up details and other concerns are optional context. Pain or worsening pain opens severity. Bleeding, numbness, injury, spreading redness or worsening opens a change prompt. Hidden details are omitted as null. New context does not change referral thresholds. Age range, fictional ID, description and duration remain required by the form.

Whisper proposes a transcript. Limited lexical rules extract flags and duration. Review additional context manually and confirm the exact current payload. Interface language is independent of speech language. No physical microphone or language accuracy study was performed.

## Verification

Baseline 97a1ae8 had 255 backend and 65 frontend passes. Run the README tests with TEST_SKINTAG=1 for the live cached integration. Final run had 258 backend passes with two TestClient deprecation warnings, 67 frontend passes, a successful Vite build and clean pip check. The binary label set reduced the old parameterized label count. Triage and referral engine sources were unchanged. CPU synthetic inference, a real model priority case, quality rejection, audit reconstruction and script-confirmed synthetic English Whisper/manual API parity were exercised. Both local servers responded. Browser flows, physical microphone, GPU, MPS and hosted inference need separate verification. Historical reports and examples preserve their original checkpoint identity. No model files or directories were deleted.
