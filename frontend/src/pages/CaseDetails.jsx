import { usePatientText } from "../i18n.js";
import { useEffect, useState } from "react";
import { FOLLOW_UP_STATUSES, getCase, getAudit, updateFollowUp, humanize } from "../services/cases.js";
import ScreeningResult from "../components/ScreeningResult.jsx";
import "./questionnaire.css";
import "./cases.css";
export default function CaseDetails({
  caseId
}) {
  const {
    tr,
    i18n
  } = usePatientText();
  const [record, setRecord] = useState(null),
    [audit, setAudit] = useState(null);
  const [error, setError] = useState(""),
    [auditError, setAuditError] = useState("");
  const [status, setStatus] = useState("PENDING_REVIEW"),
    [note, setNote] = useState("");
  const [saving, setSaving] = useState(false),
    [notice, setNotice] = useState(""),
    [saveError, setSaveError] = useState("");
  const [refresh, setRefresh] = useState(0);
  useEffect(() => {
    let active = true;
    setRecord(null);
    setAudit(null);
    setError("");
    setAuditError("");
    setNotice("");
    setSaveError("");
    getCase(caseId).then(v => {
      if (active) {
        setRecord(v);
        setStatus(v.follow_up.follow_up_status);
        setNote(v.follow_up.note);
      }
    }).catch(e => {
      if (active) setError(e.message);
    });
    getAudit(caseId).then(v => {
      if (active) setAudit(v);
    }).catch(e => {
      if (active) setAuditError(e.message);
    });
    return () => {
      active = false;
    };
  }, [caseId, refresh]);
  async function save(e) {
    e.preventDefault();
    if (saving) return;
    setSaving(true);
    setSaveError("");
    setNotice("");
    try {
      const follow_up = await updateFollowUp(caseId, {
        follow_up_status: status,
        note,
        revision: record.follow_up.revision
      });
      setRecord({
        ...record,
        follow_up
      });
      setNotice("Demo follow-up saved. The original screening decision is unchanged.");
    } catch (e) {
      setSaveError(e.message);
    } finally {
      setSaving(false);
    }
  }
  return <section className="case-workspace">
    <a className="back-link" href="#/cases">{tr("\u2190 Back to follow-up")}</a>
    <div className="eyebrow">{tr("Demonstration record")}</div><h1>{tr("Decision & follow-up")}</h1>
    <p className="case-id">{tr("Case")} {caseId}</p>
    <button className="secondary-button" disabled={saving} onClick={() => setRefresh(n => n + 1)}>{tr("Reload case")}</button>
    {tr(error && <div role="alert" className="form-error">{tr(error)}</div>)}
    {tr(!record && !error && <p role="status">{tr("Loading case\u2026")}</p>)}
    {tr(record && <>
      <p>{tr(record.is_seeded ? "Seeded fictional scenario" : "Submitted demo case")}</p>
      {tr(audit ? <ScreeningResult result={{
        ...audit.result,
        persistence: "saved"
      }} readOnly /> : <section className="screening-result"><h2>{tr(humanize(record.referral_level))}</h2><p>{tr(record.human_review_required ? "Human review required" : "Human review was not flagged")}</p><p>{tr(auditError || "Loading original audit…")}</p></section>)}
      {tr(auditError && <div role="alert" className="form-error">{tr(auditError)}</div>)}
      {tr(audit && <details className="audit-details"><summary>{tr("Technical Details \xB7 Decision audit")}</summary>
        <p>{tr("Immutable result snapshot \xB7 schema")}{tr(audit.schema_version)} · {tr(new Date(audit.timestamp).toLocaleString())}{tr(". Steps reflect actual processing order; skipped stages were not executed.")}</p>
        {tr(audit.result.input_metadata && <dl className="voice-audit">{tr(Object.entries(audit.result.input_metadata).map(([key, value]) => <div key={key}><dt>{tr(humanize(key))}</dt><dd>{tr(value == null ? "Not available" : typeof value === "boolean" ? value ? "Yes" : "No" : humanize(value))}</dd></div>))}</dl>)}
        <ol className="audit-timeline">{tr(audit.timeline.map((s, i) => <li key={s.stage}><span className="timeline-number">{tr(i + 1)}</span><div><strong>{tr(s.stage)}</strong><p>{tr(humanize(s.status))}</p>{tr(s.reason_codes.length > 0 && <small>{tr(s.reason_codes.join(", "))}</small>)}</div></li>))}</ol>
        <h3>{tr("Reason codes by source")}</h3><div className="audit-reasons">{tr(audit.reasons.map(r => <article key={`${r.source}-${r.code}`}><small>{tr(humanize(r.source))}</small><strong>{tr(r.code)}</strong><p>{tr(r.description)}</p></article>))}</div>
      </details>)}
      <form className="follow-up-form" onSubmit={save}>
        <div className="eyebrow">{tr("Demonstration follow-up")}</div><h2>{tr("Review status")}</h2>
        <p>{tr("These labels record a demo workflow, not evidence of clinician review or recovery. No notifications, referrals or appointments are sent.")}</p>
        <p>{tr("Current saved status:")} <strong>{tr(humanize(record.follow_up.follow_up_status))}</strong><br />{tr("Last Updated:")} {new Date(record.follow_up.updated_at).toLocaleString(i18n.resolvedLanguage)}</p>
        <fieldset disabled={saving}>
          <label>{tr("Status")}<select value={status} onChange={e => setStatus(e.target.value)}>{tr(FOLLOW_UP_STATUSES.map(s => <option key={s} value={s}>{tr(humanize(s))}</option>))}</select></label>
          <label>{tr("Follow-up note")}<textarea rows={3} maxLength={500} value={note} onChange={e => setNote(e.target.value)} placeholder={tr("Fictional workflow notes only. No names, patient details or secrets.")} /></label>
          <small>{tr(note.length)}{tr("/500 \xB7 Notes are stored locally. Use fictional information only.")}</small>
          <button className="submit-button" type="submit">{tr(saving ? "Saving…" : "Save follow-up")}</button>
        </fieldset>
        {tr(saveError && <div role="alert" className="form-error">{tr(saveError)}</div>)}
        {tr(notice && <p role="status" className="save-notice">{tr(notice)}</p>)}
      </form>
    </>)}
  </section>;
}
