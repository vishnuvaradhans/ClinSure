import { request, validateScreeningResult } from "./api.js";

export const FOLLOW_UP_STATUSES = ["PENDING_REVIEW", "REVIEWED", "REFERRED", "FOLLOW_UP_REQUIRED", "CLOSED"];
export const REFERRAL_LEVELS = ["SELF_CARE", "ROUTINE_REVIEW", "CLINICAL_REVIEW", "PRIORITY_REVIEW", "HUMAN_REVIEW"];
export const humanize = value => value ? value.replaceAll("_", " ").toLowerCase().replace(/^./, s => s.toUpperCase()) : "No referral · image retake";
const date = value => typeof value === "string" && Number.isFinite(Date.parse(value));
const id = value => typeof value === "string" && /^[0-9a-f-]{36}$/i.test(value);
const codes = value => Array.isArray(value) && value.every(x => typeof x === "string");
const invalid = () => { throw new Error("Unexpected demo record. No missing audit information will be fabricated."); };

export function validateFollowUp(value) {
  if (!value || !id(value.case_id) || !FOLLOW_UP_STATUSES.includes(value.follow_up_status) ||
      typeof value.note !== "string" || value.note.length > 500 || !date(value.updated_at) ||
      !Number.isInteger(value.revision) || value.revision < 1) invalid();
  return value;
}
export function validateCase(value) {
  if (!value || !id(value.case_id) || !date(value.created_at) || typeof value.human_review_required !== "boolean" ||
    typeof value.is_seeded !== "boolean" || value.data_label !== "DEMO / FICTIONAL DATA" || typeof value.scenario !== "string" ||
    !(value.status === "completed" ? REFERRAL_LEVELS.includes(value.referral_level) : value.status === "image_retake_required" && value.referral_level === null)) invalid();
  validateFollowUp(value.follow_up);
  if (value.follow_up.case_id !== value.case_id) invalid();
  return value;
}
export async function getCases(filters = {}) {
  const query = new URLSearchParams(Object.entries(filters).filter(([,v]) => v !== "" && v != null));
  const value = await request(`/api/cases?${query}`);
  if (!value || !Array.isArray(value.items) || !Number.isInteger(value.total) || value.total < 0 ||
      !Number.isInteger(value.offset) || !Number.isInteger(value.limit) || value.limit < 1) invalid();
  value.items.forEach(validateCase);
  return value;
}
export async function getCase(caseId) {
  const value = validateCase(await request(`/api/cases/${encodeURIComponent(caseId)}`));
  if (value.case_id !== caseId) invalid();
  return value;
}
export async function getAudit(caseId) {
  const value = await request(`/api/cases/${encodeURIComponent(caseId)}/audit`);
  if (!value || value.schema_version !== 1 || value.case_id !== caseId || !date(value.timestamp) ||
      !Array.isArray(value.timeline) || value.timeline.length === 0 || !Array.isArray(value.reasons) || !codes(value.reason_codes) ||
      !value.timeline.every(s => s && typeof s.stage === "string" && typeof s.status === "string" && codes(s.reason_codes)) ||
      !value.reasons.every(r => r && [r.source,r.code,r.description].every(x => typeof x === "string"))) invalid();
  validateScreeningResult(value.result);
  if (value.result.case_id !== caseId || value.final_referral !== value.result.referral_level || value.human_review_required !== value.result.human_review_required) invalid();
  return value;
}
export async function updateFollowUp(caseId, changes) {
  const value = validateFollowUp(await request(`/api/follow-ups/${encodeURIComponent(caseId)}`, {
    method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify(changes),
  }));
  if (value.case_id !== caseId) invalid();
  return value;
}
export async function getDemoMetrics() {
  const value = await request("/api/demo-metrics");
  if (!value || value.data_label !== "PROTOTYPE / DEMO METRICS" ||
      !["total_cases", "priority_reviews", "human_reviews", "pending_follow_ups"].every(k => Number.isInteger(value[k]) && value[k] >= 0)) invalid();
  return value;
}
