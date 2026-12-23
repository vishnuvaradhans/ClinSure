// Contract validation only. Referral decisions and safety rules remain in Python.
const codes = value => Array.isArray(value) && value.every(code => typeof code === "string");
const unit = value => Number.isFinite(value) && value >= 0 && value <= 1;
const optionalUnit = value => value === null || unit(value);
const levels = ["SELF_CARE", "ROUTINE_REVIEW", "CLINICAL_REVIEW", "PRIORITY_REVIEW", "HUMAN_REVIEW"];

export function hasValidSafety(result) {
  if (result?.status === "image_retake_required") {
    return result.uncertainty == null && result.contradiction == null && result.safety == null;
  }
  const { safety: s, uncertainty: u, contradiction: c } = result || {};
  const m = u?.metrics;
  const t = u?.thresholds;
  return Boolean(s && u && c && m && t &&
    typeof result.human_review_required === "boolean" &&
    typeof s.policy_version === "string" && levels.includes(s.questionnaire_referral_level) &&
    codes(s.questionnaire_reason_codes) && codes(s.reason_codes) && codes(s.human_review_triggers) &&
    typeof s.questionnaire_human_review_required === "boolean" &&
    s.questionnaire_urgency_preserved === true && typeof s.ai_signal_used_as_evidence === "boolean" &&
    s.image_assessment_requested === Boolean(result.image_quality) &&
    u.assessed === s.image_assessment_requested && typeof u.uncertain === "boolean" && codes(u.reason_codes) &&
    ["UNVERIFIED", "UNSUPPORTED", "NOT_APPLICABLE"].includes(u.domain_status) &&
    optionalUnit(m.top_score) && optionalUnit(m.second_score) && optionalUnit(m.top_score_margin) &&
    (m.score_sum === null || (Number.isFinite(m.score_sum) && m.score_sum >= 0)) &&
    Number.isInteger(m.prediction_count) && m.prediction_count >= 0 &&
    unit(t.model_confidence) && unit(t.top_score_margin) && unit(t.score_sum_tolerance) &&
    ["NOT_APPLICABLE", "COMPARISON_UNAVAILABLE", "POSSIBLE_MISMATCH", "CONTRADICTION_DETECTED", "NO_CONTRADICTION_DETECTED"].includes(c.status) &&
    codes(c.reason_codes) && codes(c.rule_ids));
}
