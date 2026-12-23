const score = value => value == null ? "Unavailable" : `${(value * 100).toFixed(1)}%`;

export default function SafetyDetails({ result, children }) {
  const { safety, uncertainty, contradiction } = result;
  if (!safety) return children;
  const metrics = uncertainty?.metrics;
  const path = [
    ["Questionnaire", safety.questionnaire_referral_level],
    ["Image quality", result.image_quality ? "PASSED" : "NOT REQUESTED"],
    ["AI signal score", score(result.model_confidence)],
    ["Uncertainty", uncertainty?.assessed ? (uncertainty.uncertain ? "UNCERTAIN" : "NO FLAGS") : "NOT APPLICABLE"],
    ["Comparison", contradiction?.status || "NOT APPLICABLE"],
    ["Final referral", result.referral_level],
    ["Human review", result.human_review_required ? "YES" : "NO"],
  ];
  return (
    <details className="safety-details">
      <summary>Technical Details · Safety checks</summary>
      <p>Deterministic decision path · {safety.policy_version}. Model confidence is not disease probability.</p>
      <ol className="decision-path" aria-label="Safety decision path">
        {path.map(([label, value]) => <li key={label}><span>{label}</span><strong>{value.replaceAll("_", " ")}</strong></li>)}
      </ol>
      <dl className="safety-metrics">
        <dt>Top model score</dt><dd>{score(metrics?.top_score)}</dd>
        <dt>Second score</dt><dd>{score(metrics?.second_score)}</dd>
        <dt>Top-two margin</dt><dd>{metrics?.top_score_margin == null ? "Unavailable" : metrics.top_score_margin.toFixed(4)}</dd>
        <dt>Prediction count / score sum</dt><dd>{metrics?.prediction_count ?? 0} / {metrics?.score_sum?.toFixed(4) ?? "Unavailable"}</dd>
        <dt>Model domain</dt><dd>{uncertainty?.domain_status}</dd>
        <dt>Questionnaire urgency preserved</dt><dd>{safety.questionnaire_urgency_preserved ? "YES" : "NO"}</dd>
        <dt>AI accepted as medical evidence</dt><dd>{safety.ai_signal_used_as_evidence ? "YES" : "NO"}</dd>
        <dt>Uncertainty codes</dt><dd>{uncertainty?.reason_codes.join(", ") || "None"}</dd>
        <dt>Comparison codes</dt><dd>{contradiction?.reason_codes.join(", ") || "None"}</dd>
        <dt>Applied comparison rules</dt><dd>{contradiction?.rule_ids.join(", ") || "None; no clinically reviewed comparison rules exist"}</dd>
        <dt>Human-review triggers</dt><dd>{safety.human_review_triggers.join(", ") || "None"}</dd>
        <dt>Safety codes</dt><dd>{safety.reason_codes.join(", ") || "None"}</dd>
        <dt>Final reason codes</dt><dd>{result.reason_codes.join(", ")}</dd>
      </dl>
      {uncertainty?.assessed && <p>Prototype thresholds: top score {uncertainty.thresholds.model_confidence}, margin {uncertainty.thresholds.top_score_margin}, score-sum tolerance {uncertainty.thresholds.score_sum_tolerance}. These are engineering thresholds and have not been clinically validated. Passing a score check does not resolve domain uncertainty.</p>}
      {children}
    </details>
  );
}
