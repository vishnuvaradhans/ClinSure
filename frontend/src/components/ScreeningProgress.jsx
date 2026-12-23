import { usePatientText } from "../i18n.js";
import { screeningProgress } from "../services/progress.js";
export default function ScreeningProgress(props) {
  const {
    tr,
    i18n
  } = usePatientText();
  return <ol className="screening-progress" aria-label={tr("Screening stages")}>{tr(screeningProgress(props).map((step, i) => <li key={step.name}><strong>{tr(i + 1)} · {tr(step.name)}</strong><span>{tr(step.state)}</span></li>))}</ol>;
}
