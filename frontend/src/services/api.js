import { hasValidSafety } from "./safetyContract.js";

export const API_BASE_URL = (
  import.meta.env?.VITE_API_BASE_URL || "http://localhost:8000"
).replace(/\/+$/, "");

export async function request(path, options = {}, timeoutMs = 8000, onProgress = null) {
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), timeoutMs);
  try {
    const response = await fetch(`${API_BASE_URL}${path}`, {
      ...options,
      signal: controller.signal,
    });
    if ([404, 409, 503].includes(response.status)) {
      const body = await response.json().catch(() => ({}));
      const messages = {
        VOICE_SESSION_EXPIRED: "Voice review expired. Record and review again, or use the questionnaire.",
        VOICE_REVIEW_REQUIRED: "Confirm the current voice answers before screening.",
        VOICE_BUSY: "Voice service is busy. Retry shortly or use the questionnaire.",
        CASE_NOT_FOUND: "This case was not found. It may belong to a previous demo database.",
        AUDIT_UNAVAILABLE: "The original audit is unavailable. No audit information has been reconstructed.",
        DATABASE_UNAVAILABLE: "The demo database is unavailable. Please retry when storage is available.",
        STORED_DATA_INVALID: "Stored demo data could not be validated. No audit information can be trusted for this response.",
        FOLLOW_UP_CONFLICT: "This follow-up changed elsewhere. Reload the case before saving again.",
        DUPLICATE_CASE_ID: "This case ID already exists; its original decision was not overwritten.",
      };
      throw new Error(messages[body.detail?.code] || `Unexpected API error (HTTP ${response.status}). Please try again.`);
    }
    if ([400, 413, 415, 422].includes(response.status)) {
      const body = await response.json().catch(() => ({}));
      const details = Array.isArray(body.detail)
        ? body.detail
            .map(
              (item) =>
                `${item.loc.filter((part) => part !== "body").join(" → ")}: ${item.msg}`,
            )
            .join("; ")
        : body.detail?.message ||
          (response.status === 413
            ? "The upload is too large. Choose an image no larger than 5 MiB."
            : typeof body.detail === "string"
              ? body.detail
              : "Check the questionnaire answers and image.");
      throw new Error(`Validation error: ${details}`);
    }
    if (!response.ok)
      throw new Error(
        `Unexpected API error (HTTP ${response.status}). Please try again.`,
      );
    if (onProgress && response.headers.get("content-type")?.includes("application/x-ndjson")) {
      return await readScreeningStream(response, onProgress);
    }
    try {
      return await response.json();
    } catch {
      throw new Error(
        "The backend returned an unreadable response. Please try again.",
      );
    }
  } catch (error) {
    if (error.name === "AbortError")
      throw new Error("The backend took too long to respond.");
    if (error instanceof TypeError)
      throw new Error(
        "Backend unavailable. Check that FastAPI is running, then try again. Your answers have been kept.",
      );
    throw new Error(error.message || "Unable to reach the backend.");
  } finally {
    clearTimeout(timeout);
  }
}

async function readScreeningStream(response, onProgress) {
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  let qualityPassed = false;
  let analyzing = false;
  try {
    while (true) {
      const { value, done } = await reader.read();
      buffer += decoder.decode(value, { stream: !done });
      if (buffer.length > 131072) throw new Error("Unexpected screening stream.");
      const lines = buffer.split("\n");
      buffer = lines.pop();
      for (const line of lines) {
        if (!line.trim()) continue;
        let event;
        try { event = JSON.parse(line); }
        catch { throw new Error("The backend returned an unreadable response."); }
        if (event.type === "error") throw new Error(event.message || "Screening failed.");
        if (event.type === "progress") {
          if (event.stage === "quality_passed") qualityPassed = true;
          if (["model_analyzing", "model_demo"].includes(event.stage)) {
            if (!qualityPassed) throw new Error("Unexpected model stage before image quality passed.");
            analyzing = true;
          }
          if (["quality_checking", "quality_passed", "model_analyzing", "model_demo"].includes(event.stage)) {
            onProgress(event.stage);
          }
        } else if (event.type === "result") {
          if (analyzing && !event.result?.image_quality?.usable) throw new Error("Unexpected model stage for a rejected image.");
          return event.result;
        }
      }
      if (done) throw new Error("Screening ended before a result arrived. Please try again.");
    }
  } finally {
    await reader.cancel();
    reader.releaseLock();
  }
}

export async function getHealth() {
  const result = await request("/api/health");
  if (result.status !== "healthy")
    throw new Error("The backend reported an unexpected health status.");
  return result;
}

export async function submitScreening(payload, image = null, onProgress = null) {
  let options = {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  };
  if (image) {
    const body = new FormData();
    body.append("questionnaire", JSON.stringify(payload));
    body.append("image", image);
    // The browser must supply the multipart boundary, not a manual Content-Type.
    options = { method: "POST", body };
  }
  if (image && onProgress) options.headers = { Accept: "application/x-ndjson" };
  const result = await request("/api/screening", options, image ? 170000 : 75000, image ? onProgress : null);
  return validateScreeningResult(result, Boolean(image));
}

export function validateScreeningResult(result, image = false) {
  const quality = result?.image_quality;
  const validQuality =
    quality &&
    typeof quality.usable === "boolean" &&
    Array.isArray(quality.issues) &&
    quality.issues.every((code) => typeof code === "string");
  const completed =
    result?.status === "completed" &&
    [
      "SELF_CARE",
      "ROUTINE_REVIEW",
      "CLINICAL_REVIEW",
      "PRIORITY_REVIEW",
      "HUMAN_REVIEW",
    ].includes(result.referral_level) &&
    (quality == null ||
      (validQuality && quality.usable && quality.issues.length === 0) ||
      (validQuality && !quality.usable && quality.issues.length > 0 &&
       result.referral_level === "PRIORITY_REVIEW" && result.human_review_required === true &&
       result.reason_codes?.includes("IMAGE_RETAKE_REQUIRED") && result.model_outputs === null &&
       result.safety?.questionnaire_referral_level === "PRIORITY_REVIEW"));
  const retake =
    result?.status === "image_retake_required" &&
    result.referral_level === null &&
    validQuality &&
    !quality.usable &&
    quality.issues.length > 0 &&
    result.model_outputs === null &&
    result.model_confidence === null;
  const model = result?.model_outputs;
  const validModel = (model == null && result?.model_confidence == null) || (
    model != null &&
    validQuality && quality.usable &&
    typeof model.model_name === "string" &&
    typeof model.mode === "string" &&
    typeof model.is_mock === "boolean" &&
    (model.mode === "mock") === model.is_mock &&
    Array.isArray(model.predictions) &&
    model.predictions.every(p => p && typeof p.label === "string" && Number.isFinite(p.score) && p.score >= 0 && p.score <= 1) &&
    Array.isArray(model.reason_codes) && model.reason_codes.every(code => typeof code === "string") &&
    (model.inference_success === true
      ? model.predictions.length > 0 && model.error === null &&
        model.top_prediction === model.predictions[0].label &&
        model.confidence === model.predictions[0].score && result.model_confidence === model.confidence
      : model.inference_success === false && typeof model.error === "string" &&
        model.predictions.length === 0 && model.top_prediction === null &&
        model.confidence === null && result.model_confidence === null)
  );
  if (
    (!completed && !retake) ||
    !validModel ||
    !hasValidSafety(result) ||
    ![undefined, null, "saved", "unavailable"].includes(result?.persistence) ||
    (image && !validQuality) ||
    !Array.isArray(result?.reason_codes) ||
    !result.reason_codes.every((code) => typeof code === "string") ||
    typeof result.message !== "string"
  ) {
    throw new Error(
      "Unexpected screening response. No recommendation can be displayed. Check the backend version and try again.",
    );
  }
  return result;
}
