import { usePatientText } from "../i18n.js";
import { useEffect, useRef, useState } from "react";
import { Camera, ImagePlus, X } from "lucide-react";
const MAX_UPLOAD_BYTES = 5 * 1024 * 1024;
export default function ImageUpload({
  file,
  error,
  onChange,
  onError,
  disabled
}) {
  const {
    tr,
    i18n
  } = usePatientText();
  const input = useRef(null);
  const [preview, setPreview] = useState("");
  useEffect(() => {
    if (!file) {
      setPreview("");
      return;
    }
    const url = URL.createObjectURL(file);
    setPreview(url);
    return () => URL.revokeObjectURL(url);
  }, [file]);
  function choose(event) {
    const selected = event.target.files?.[0];
    if (!selected) return;
    onError("");
    onChange(null);
    if (!["image/jpeg", "image/png"].includes(selected.type)) {
      onError("Choose a JPG, JPEG, or PNG image.");
    } else if (selected.size === 0) {
      onError("This file is empty. Choose another image.");
    } else if (selected.size > MAX_UPLOAD_BYTES) {
      onError("The image is too large. Choose an image no larger than 5 MiB.");
    } else {
      onChange(selected);
    }
    event.target.value = "";
  }
  function remove() {
    onChange(null);
    onError("");
  }
  return <fieldset className="image-upload" disabled={disabled}>
      <legend>{tr("3. Add a photo")} <span>{tr("Optional")}</span>
      </legend>
      <p>{tr("Use a non-identifying demo image. The optional model supports dermoscopic skin-lesion research images, not general wounds or ordinary smartphone photos.")}</p>
      <p className="image-hint">{tr("JPG or PNG \xB7 Up to 5 MiB. We check photo quality before analysis.")}</p>
      <input ref={input} className="image-file-input" id="screening-image" type="file" accept="image/jpeg,image/png,.jpg,.jpeg,.png" aria-label={tr("Upload skin lesion demo image")} onChange={choose} />
      <div className={`upload-panel ${file ? "has-image" : ""}`}>
        {tr(preview && file ? <img className="image-preview" src={preview} alt={tr("Selected image preview")} onError={() => onError("This image cannot be previewed. Choose another JPG or PNG image.")} /> : <span className="upload-symbol">
            <Camera size={30} strokeWidth={1.5} />
          </span>)}
        <div className="upload-content">
          <strong>
            {tr(file ? file.name : "Add a photo for a quality check")}
          </strong>
          <p>
            {tr(file ? `${(file.size / 1024).toFixed(0)} KiB · ${tr("Selected for this submission")}` : "You can also submit the questionnaire without an image.")}
          </p>
          <div className="upload-actions">
            <button className="secondary-button" type="button" onClick={() => input.current?.click()}>
              <ImagePlus size={16} />
              {tr(file ? "Change image" : "Choose image")}
            </button>
            {tr((file || error) && <button className="remove-image" type="button" onClick={remove}>
                <X size={15} />{tr("Remove image")}</button>)}
          </div>
        </div>
      </div>
      {tr(error && <div className="form-error" role="alert">
          {tr(error)}
        </div>)}
      <p className="image-hint">{tr("ClinSure does not permanently store uploads. In local mode, images stay on this server. If a hosted model is configured, quality-approved images are sent to that provider; its data policy applies. Use fictional cases only.")}</p>
    </fieldset>;
}
