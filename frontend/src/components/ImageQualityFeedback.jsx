import { usePatientText } from "../i18n.js";
import { Camera, CheckCircle2 } from "lucide-react";
const messages = {
  IMAGE_TOO_BLURRY: "The image appears blurry. Please retake the photo while keeping the camera steady.",
  IMAGE_TOO_DARK: "The image is too dark. Please retake it in better lighting.",
  IMAGE_TOO_BRIGHT: "The image is too bright. Please retake it with less glare or direct light.",
  IMAGE_LOW_RESOLUTION: "The image resolution is too low. Please upload a clearer photo.",
  IMAGE_LOW_CONTRAST: "The image has too little contrast. Please retake it with even lighting and a clear view of the area."
};
export default function ImageQualityFeedback({
  quality
}) {
  const {
    tr,
    i18n
  } = usePatientText();
  if (!quality) return null;
  const Icon = quality.usable ? CheckCircle2 : Camera;
  return <section className={`quality-feedback ${quality.usable ? "quality-pass" : "quality-fail"}`} aria-label={tr("Image quality result")}>
      <h3>
        <Icon size={21} />
        {tr(quality.usable ? "Image quality check passed." : "A clearer image is needed.")}
      </h3>
      {tr(quality.usable ? <p>{tr("The photo is clear enough to process. This does not establish medical suitability or reliability.")}</p> : <ul>
          {tr(quality.issues.map(issue => <li key={issue}>
              {tr(messages[issue] || "Please upload another clear, well-lit photo.")}
            </li>))}
        </ul>)}
      <details>
        <summary>{tr("Technical Details")}</summary>
        <dl>
          <dt>{tr("Dimensions")}</dt>
          <dd>
            {tr(quality.width)} × {tr(quality.height)}{tr("px")}</dd>
          <dt>{tr("Blur score")}</dt>
          <dd>{tr(quality.blur_score)}</dd>
          <dt>{tr("Brightness")}</dt>
          <dd>{tr(quality.brightness_score)}</dd>
          <dt>{tr("Contrast")}</dt>
          <dd>{tr(quality.contrast_score)}</dd>
          <dt>{tr("Issue codes")}</dt>
          <dd>{tr(quality.issues.join(", ") || "None")}</dd>
        </dl>
        <p>{tr("Engineering metrics only. Thresholds are not clinically validated.")}</p>
      </details>
    </section>;
}
