import { usePatientText } from "../i18n.js";
import { useEffect, useState } from "react";
import { FOLLOW_UP_STATUSES, REFERRAL_LEVELS, getCases, humanize } from "../services/cases.js";
import "./cases.css";
export default function Cases() {
  const {
    tr,
    i18n
  } = usePatientText();
  const [filters, setFilters] = useState({
    referral_level: "",
    human_review_required: "",
    follow_up_status: ""
  });
  const [offset, setOffset] = useState(0);
  const [refresh, setRefresh] = useState(0);
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  useEffect(() => {
    let active = true;
    setData(null);
    setError("");
    getCases({
      ...filters,
      offset,
      limit: 12
    }).then(v => {
      if (active) setData(v);
    }).catch(e => {
      if (active) setError(e.message);
    });
    return () => {
      active = false;
    };
  }, [filters, offset, refresh]);
  function filter(key, value) {
    setFilters({
      ...filters,
      [key]: value
    });
    setOffset(0);
  }
  return <section className="case-workspace">
    <div className="eyebrow">{tr("Demonstration records")}</div><h1>{tr("Follow-up")}</h1>
    <p>{tr("Review your screening guidance and follow-up status. These are demonstration records; no clinician is contacted.")}</p>
    <div className="tracker-filters">
      <label>{tr("Referral")}<select value={filters.referral_level} onChange={e => filter("referral_level", e.target.value)}><option value="">{tr("All referrals / retakes")}</option>{tr(REFERRAL_LEVELS.map(s => <option key={s} value={s}>{tr(humanize(s))}</option>))}</select></label>
      <label>{tr("Human review")}<select value={filters.human_review_required} onChange={e => filter("human_review_required", e.target.value)}><option value="">{tr("All cases")}</option><option value="true">{tr("Required")}</option><option value="false">{tr("Not flagged")}</option></select></label>
      <label>{tr("Review status")}<select value={filters.follow_up_status} onChange={e => filter("follow_up_status", e.target.value)}><option value="">{tr("All statuses")}</option>{tr(FOLLOW_UP_STATUSES.map(s => <option key={s} value={s}>{tr(humanize(s))}</option>))}</select></label>
    </div>
    <button className="secondary-button" onClick={() => setRefresh(n => n + 1)}>{tr("Refresh")}</button>
    {tr(error && <div role="alert" className="form-error">{tr(error)}</div>)}
    {tr(!data && !error && <p role="status">{tr("Loading cases\u2026")}</p>)}
    {tr(data && <><p role="status">{data.total} {tr("matching cases")}</p><div className="case-card-grid">{tr(data.items.map(c => <a className={`case-card case-${c.referral_level}`} key={c.case_id} href={`#/cases/${c.case_id}`}>
      <span className="demo-badge">{tr("Demonstration records \xB7")}{tr(c.is_seeded ? "Example" : "Submitted")}</span>
      <h2>{tr(humanize(c.referral_level))}</h2>
      {tr(c.human_review_required && <span className="review-pill">{tr("Human review required")}</span>)}
      <p>{tr("Follow-up:")} <b>{tr(humanize(c.follow_up.follow_up_status))}</b></p>
      <small>{tr("Case")} {c.case_id}<br />{tr(new Date(c.created_at).toLocaleString())}</small>
      <span className="case-open">{tr("View follow-up \u2192")}</span>
    </a>))}</div>{tr(data.items.length === 0 && <p>{tr("No cases match these filters.")}</p>)}
    <div className="form-actions"><button className="secondary-button" disabled={offset === 0} onClick={() => setOffset(n => Math.max(0, n - 12))}>{tr("Previous")}</button><button className="secondary-button" disabled={offset + data.items.length >= data.total} onClick={() => setOffset(n => n + 12)}>{tr("Next")}</button></div></>)}
  </section>;
}
