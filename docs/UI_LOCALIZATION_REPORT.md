# ClinSure UI polish and localization handoff

Completed 24 September 2026. This update changes frontend presentation only.

## 1. Files created
- frontend/src/i18n.js
- frontend/src/locales/en.json
- frontend/src/locales/ta.json
- frontend/src/locales/hi.json
- frontend/src/components/LanguageSelector.jsx
- frontend/src/patient.css
- frontend/src/services/localization.test.js
- docs/UI_LOCALIZATION_REPORT.md

## 2. Files modified
- frontend/package.json and package-lock.json: i18next/react-i18next dependencies.
- frontend/src/main.jsx: initialize localization and load patient styles.
- frontend/src/pages/Dashboard.jsx, Questionnaire.jsx, Cases.jsx, CaseDetails.jsx.
- frontend/src/components/SystemStatus.jsx, ThemeToggle.jsx, VoiceInput.jsx, ReadAloud.jsx, ScreeningProgress.jsx, ScreeningResult.jsx, ImageUpload.jsx, ImageQualityFeedback.jsx, SafetyDetails.jsx.
- frontend/src/services/textToSpeech.js: language-matched read-aloud.
- README.md and PROJECT_CONTEXT.md: current UI notes.
No backend code, schema, API contracts, model configuration or safety thresholds changed.

## 3. Localization architecture
Bundled react-i18next resources with fixed English source-text keys. Display translation occurs at render time; payload values, referral enums, reason codes, saved audits and user-entered answers are untouched. The five referral titles map from existing backend codes. Exact backend message variants have separate fixed translations, including the two image-review variants and retake guidance. No runtime translation service or LLM is used. Unsupported strings retain their source value.
The header selection persists in localStorage when available and sets the document language. Switching language retains the current form state. User-provided narrative text is not translated. Technical details remain primarily English.
Read-aloud receives exactly the displayed translated referral message, runs only on explicit play, and stops when message/language changes. Tamil/Hindi require an installed matching browser voice; otherwise a localized error preserves the written result.

## 4. Languages
English, Tamil (தமிழ்), Hindi (हिन्दी). Interface language is independent of the existing speech-input language selector. Speech transcription/extraction capabilities and experimental limitations are unchanged. Fixed translations have not been independently reviewed by a medical translator.

## 5. Main UI changes
Patient-focused hero, Start Screening / Use Voice / View Follow-up actions, Home / Screening / Voice / Follow-up navigation, four-step Lucide-icon explanation, simple system-ready indicator, consistent spacing/control/radius/focus tokens, quieter result cards and responsive follow-up cards. Existing theme preference is retained. Visible footer explains screening-only/no diagnosis and demonstration limitations.

## 6. Developer information
Removed milestone/phase cards, prominent developer status, API documentation links and future-feature content from the landing page. Model internals, confidence, safety metrics and audit details remain in collapsed Technical Details sections. Actual mock data still has truthful demo labeling. No clinician contact or appointment is implied.

## 7. Mobile and browser checks
Verified DOM widths with no horizontal overflow at 390px, 768px and 1280px. Inspected Tamil mobile dark theme and English desktop light theme visually. Verified Hindi tablet, Hindi mobile referral and mobile follow-up layout. Language switching preserved a typed case identifier. Viewport override was reset after checks.
Browser smoke checks: Home and Start Screening, all three interface languages, typed screening submission, localized saved result, follow-up navigation and saving a fictional follow-up status/note, voice route and disabled confirmation before transcript review, localized upload rejection. No browser console errors were captured.
Fictional screening created for verification: 5260d63c-5db1-4061-afe7-586d8c642a46. Its follow-up note clearly identifies UI verification; no existing user case was edited.
Browser upload tooling delivered a nonempty local image fixture as a zero-byte file. The UI rejected it correctly and displayed a Tamil error. Consequently a successful image upload/inference was not revalidated end-to-end in this browser pass; the unchanged image gate and processing behavior passed automated tests. Physical microphone recording and installed Tamil/Hindi voice audio were not acoustically tested.

## 8. Accessibility
Localized accessible language label, native select, document lang, skip link, semantic headings/navigation/fieldsets, retained associated form labels, visible keyboard focus, result-heading focus, descriptive buttons and non-color status text. Existing voice pressed/disabled states and explicit confirmation remain. Reduced-motion preference is respected. This was a targeted accessibility pass, not a full screen-reader certification.

## 9. Tests
Frontend: 65 passed (59 existing plus 6 localization/read-aloud checks).
Backend: 255 passed; two dependency deprecation warnings only.
All eight protected backend safety files match docs/phase5-safety-baseline.json SHA-256 values.
Checked all five triage message templates and both extra image-review templates exist in all three locales. Added tests cover key parity, nonempty translations, presentation-only switching, unchanged code/input objects, exact Tamil/Hindi spoken text and missing-voice fallback. Existing tests cover API payloads, image quality gate, voice confirmation, audit and follow-up invariants.

## 10. Production build
npm run build passes. The Vite production bundle contains all three fixed locale resources; no translation network dependency is introduced.
