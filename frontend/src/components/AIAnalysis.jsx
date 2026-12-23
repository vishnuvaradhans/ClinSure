const failures = {
  MODEL_DISABLED: "AI analysis is disabled for this server.",
  MODEL_TOKEN_MISSING: "AI analysis is unavailable: model access is not configured.",
  MODEL_CONFIGURATION_ERROR: "AI analysis is unavailable: model configuration needs attention.",
  MODEL_UNAVAILABLE: "AI analysis is unavailable. No model signal was produced.",
  MODEL_TIMEOUT: "AI analysis timed out. No model signal was produced.",
  MODEL_UNSUPPORTED_IMAGE: "The model could not process this image.",
  MODEL_RESPONSE_INVALID: "AI analysis returned an invalid response. No model signal was accepted.",
  MODEL_ERROR: "AI analysis could not be completed. No model signal was produced.",
};

export default function AIAnalysis({ model }) {
  if (!model) return null;
  return (
    <section className="ai-analysis" aria-label="AI analysis result">
      <div className="eyebrow">SEPARATE IMAGE SIGNAL</div>
      <h3>AI Analysis {model.is_mock && <span className="demo-badge">FAKE DEMO DATA</span>}</h3>
      {model.inference_success ? (
        <>
          <p>{model.is_mock ? "Demo pattern supplied. No pretrained model ran." : "Visual pattern signal returned."}</p>
          <p className="model-score">{(model.confidence * 100).toFixed(1)}% <span>model output score</span></p>
          <p>This score is not a disease probability and does not indicate that an image is medically safe.</p>
        </>
      ) : <p>{failures[model.error] || "AI analysis is unavailable. No model signal was produced."}</p>}
      <p><strong>AI output is an internal screening signal and is not a medical diagnosis.</strong></p>
      <p>The deterministic safety engine assesses uncertainty and can require human review. Model classes never generate advice or reduce questionnaire urgency.</p>
      <p className="image-hint">Research scope: dermoscopic skin-lesion images. General wounds and ordinary smartphone photos are outside the intended research domain; this prototype has no clinical validation.</p>
      <details>
        <summary>Developer / demo model details</summary>
        <p className="model-id">Model: {model.model_name}<br />Revision: {model.model_revision}<br />Mode: {model.mode}</p>
        <p>Codes: {model.reason_codes.join(", ")}</p>
        {model.predictions.length > 0 && (
          <table><thead><tr><th>Internal class</th><th>Output score</th></tr></thead>
            <tbody>{model.predictions.map(p => <tr key={p.label}><td>{p.label}</td><td>{(p.score * 100).toFixed(2)}%</td></tr>)}</tbody>
          </table>
        )}
      </details>
    </section>
  );
}
