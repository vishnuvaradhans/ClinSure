import { usePatientText } from "../i18n.js";
import { useEffect, useRef } from "react";
import ImageQualityFeedback from "./ImageQualityFeedback.jsx";
import AIAnalysis from "./AIAnalysis.jsx";
import ScreeningProgress from "./ScreeningProgress.jsx";
import ReadAloud from "./ReadAloud.jsx";
import SafetyDetails from "./SafetyDetails.jsx";
const titles = {
  SELF_CARE: "Self-care guidance",
  ROUTINE_REVIEW: "Routine Review Recommended",
  CLINICAL_REVIEW: "Clinical Review Recommended",
  PRIORITY_REVIEW: "Priority Review Recommended",
  HUMAN_REVIEW: "Human Review Required"
};
const reasons = {
  SPOT_CHANGED: "Change in size, shape or color",
  BLEEDING_OR_NONHEALING: "Bleeding, oozing, crusting or not healing",
  SPREADING_OR_INFLAMED: "Spreading redness or swelling, warmth or pus",
  FEVER_OR_SEVERE_PAIN: "Fever or severe pain",
  PAIN_PRESENT: "Pain reported",
  WORSENING_PAIN: "Pain is getting worse",
  SWELLING_PRESENT: "Swelling reported",
  REDNESS_PRESENT: "Redness reported",
  SPREADING_REDNESS: "Redness is spreading",
  FEVER_PRESENT: "Fever reported",
  BLEEDING_PRESENT: "Bleeding reported",
  DISCHARGE_PRESENT: "Discharge or pus reported",
  NUMBNESS_PRESENT: "Numbness or loss of feeling reported",
  RECENT_INJURY: "Recent injury reported",
  WORSENING_SYMPTOMS: "Symptoms are worsening",
  PERSISTENT_SYMPTOMS: "Symptoms have persisted for at least seven days",
  INCOMPLETE_QUESTIONNAIRE: "Some questionnaire answers are missing",
  NO_RULE_TRIGGERS: "No listed symptom rule was triggered"
};
export default function ScreeningResult({
  result,
  onEdit,
  onReset,
  readOnly = false
}) {
  const {
    tr,
    i18n
  } = usePatientText();
  const retake = result.status === "image_retake_required";
  const heading = useRef(null);
  useEffect(() => {
    heading.current?.focus();
  }, []);
  return <section className={`screening-result result-${result.referral_level}`} aria-labelledby="result-title">
    <div className="eyebrow">{tr(retake ? "IMAGE RETAKE REQUIRED" : "YOUR NEXT STEP")}</div>
    <h2 id="result-title" ref={heading} tabIndex={-1}>{tr(retake ? "Please retake the image" : titles[result.referral_level])}</h2>
    <p className="recommendation">{tr(result.message)}</p>
    <ReadAloud message={tr(result.message)} language={i18n.resolvedLanguage} />
    {tr(readOnly && <ScreeningProgress result={result} />)}
    {tr(result.input_metadata?.is_mock && <p className="demo-badge">{tr("FAKE DEMO VOICE INPUT \xB7 Mock transcript was used")}</p>)}
    {tr(result.human_review_required && <section className="human-review-notice" aria-label={tr("Human review required")}>
      <h3>{tr("Human Review Required")}</h3>
      <p>{tr("The available information is incomplete, uncertain, or could not be safely reconciled. A healthcare professional should review this case.")}</p>
      {tr(result.referral_level === "PRIORITY_REVIEW" && <p><strong>{tr("Prompt medical evaluation remains the priority. Do not wait for a separate review.")}</strong></p>)}
      <p>{tr("No clinician is contacted and no appointment is booked.")}</p>
    </section>)}
    <ImageQualityFeedback quality={result.image_quality} />
    {tr(!retake && result.image_quality?.usable && <div className="image-signal-notice">
      {tr(result.model_outputs?.is_mock && <strong className="demo-badge">{tr("FAKE DEMO DATA \xB7 No pretrained model ran")}</strong>)}
      <p>{tr(result.model_outputs?.inference_success ? "An image signal was returned, but its suitability could not be verified." : "Image analysis was unavailable. A failed analysis is not evidence of safety.")}</p>
    </div>)}
    {tr(!retake && <><h3>{tr("Questionnaire findings")}</h3><ul>{tr((result.safety?.questionnaire_reason_codes || result.reason_codes).map(code => <li key={code}>{tr(reasons[code] || code.replaceAll("_", " "))}</li>))}</ul></>)}
    {tr(retake && <p className="retake-note">{tr("No referral was generated for this submission.")} {tr(readOnly ? "The original workflow stopped at the quality gate. Start a new screening for another submission." : "Your answers are kept so you can replace the image, or remove it and submit the questionnaire alone.")}</p>)}
    {tr(readOnly && !retake && <SafetyDetails result={result}>{tr(result.image_quality?.usable && <AIAnalysis model={result.model_outputs} />)}</SafetyDetails>)}
    <p className="result-meta">{tr("Case ID:")} {result.case_id}<br />{tr("Created:")} {new Date(result.created_at).toLocaleString(i18n.resolvedLanguage)}</p>
    <div className="storage-notice" role="status">{tr(result.persistence === "saved" ? <>{tr("Saved locally.")}{tr(!readOnly && <a href={`#/cases/${result.case_id}`}>{tr("View follow-up \u2192")}</a>)}</> : result.persistence === "unavailable" ? "The referral is available, but the demo database could not save this case. It will not appear in the tracker. The decision above is unchanged." : "This result has no confirmed persistence status.")}</div>
    {tr(!readOnly && <div className="form-actions"><button type="button" className="submit-button" onClick={onEdit}>{tr(retake ? "Replace image / edit answers" : "Edit answers")}</button><button type="button" className="secondary-button" onClick={onReset}>{tr("Start a new case")}</button></div>)}
  </section>;
}
