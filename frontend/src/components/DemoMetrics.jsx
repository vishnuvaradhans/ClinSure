import { useEffect, useState } from "react";
import { getDemoMetrics } from "../services/cases.js";

export default function DemoMetrics() {
  const [metrics, setMetrics] = useState(null);
  const [error, setError] = useState("");
  const [refresh, setRefresh] = useState(0);
  useEffect(() => {
    let active = true;
    getDemoMetrics().then(v => { if(active) {setMetrics(v);setError("");} }).catch(e => { if(active) {setMetrics(null);setError(e.message);} });
    const reload = () => setRefresh(n => n+1);
    window.addEventListener("clinsure-saved", reload);
    return () => {active=false;window.removeEventListener("clinsure-saved",reload);};
  }, [refresh]);
  return <section className="demo-overview" aria-label="Prototype demo metrics">
    <div className="section-heading"><div><div className="eyebrow">PROTOTYPE / DEMO METRICS</div><h2>From screening to follow-up.</h2></div><a className="secondary-button" href="#/cases">View case tracker →</a></div>
    <p>Fictional workflow activity, not clinical statistics. Closing a follow-up never changes its original referral.</p>
    {error ? <div role="alert" className="form-error">{error} <button onClick={() => setRefresh(n=>n+1)}>Retry metrics</button></div> :
      <div className="demo-metric-grid">{[["total_cases","Total demo cases"],["priority_reviews","Priority reviews"],["human_reviews","Human reviews required"],["pending_follow_ups","Pending follow-ups"]].map(([key,label]) => <article key={key}><span>{label}</span><strong>{metrics ? metrics[key] : "—"}</strong></article>)}</div>}
  </section>;
}
