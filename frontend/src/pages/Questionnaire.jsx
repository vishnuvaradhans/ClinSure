import { usePatientText } from "../i18n.js";
import { useEffect, useRef, useState } from "react";
import { submitScreening } from "../services/api.js";
import ScreeningResult from "../components/ScreeningResult.jsx";
import ScreeningProgress from "../components/ScreeningProgress.jsx";
import VoiceInput from "../components/VoiceInput.jsx";
import { confirmVoice } from "../services/voice.js";
import {createReadback} from "../services/textToSpeech.js";
import {getVoiceConfig} from "../services/voice.js";
import ImageUpload from "../components/ImageUpload.jsx";
import "./questionnaire.css";
import {questions, normalize, branches} from "../services/questionnaire.js";
const emptyForm = () => ({
  patient_id: "",
  age_range: "",
  duration_days: "",
  description: "",
  answers: {}
});
export default function Questionnaire({
  recorderFactory,
  initialMethod = "TYPED"
}) {
  const {
    tr,
    i18n
  } = usePatientText();
  const [form, setForm] = useState(emptyForm);
  const [loading, setLoading] = useState(false);
  const [stage, setStage] = useState("");
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);
  const [image, setImage] = useState(null);
  const [imageError, setImageError] = useState("");
  const [method, setMethod] = useState(initialMethod);
  const [voiceSession, setVoiceSession] = useState(null);
  const [confirmed, setConfirmed] = useState(false);
  useEffect(() => {
    if (initialMethod === "VOICE") setMethod("VOICE");
  }, [initialMethod]);
  const reviewHeading = useRef(null);
  const [review, setReview] = useState(false);
  useEffect(() => { if (review) reviewHeading.current?.focus(); }, [review]);
  const visible = branches(form.answers);
  const remaining = questions.filter(([key]) => form.answers[key] === undefined).length;
  const change = e => {
    setReview(false);
    update(e);
  };
  const context = (key, label, limit = 100) => <label>{tr(label)}
    <input name={key} maxLength={limit} value={form[key] ?? ""} onChange={change} />
  </label>;
  const selection = (key, label, choices) => <label>{tr(label)}
    <select name={key} value={form[key] ?? ""} onChange={change}>
      <option value="">{tr("Unknown")}</option>
      {choices.map(([value,text]) => <option key={value} value={value}>{tr(text)}</option>)}
    </select>
  </label>;
  const binary = [["yes","Yes"],["no","No"]];
  const reader = useRef(null);
  const reading = useRef(0);
  const [speaking, setSpeaking] = useState(false);
  function stopQuestions() {
    reading.current++;
    reader.current?.stop();
    setSpeaking(false);
  }
  useEffect(() => () => {reading.current++; reader.current?.stop();}, [method, i18n.resolvedLanguage, result]);
  async function readQuestions() {
    stopQuestions();
    const id = reading.current;
    const prompts = ["Age range","Describe the symptoms","Which body area is affected?", "When did it start?",
      "Symptom duration (days)", ...questions.map(([,label]) => label),
      ...(visible.severity ? ["How strong is the pain?"] : []),
      ...(visible.detail ? ["What changed and when?"] : []),
      "Has this happened before?", "Have you received care for this?", "Any other concerns?"];
    try {
      const {tts_mode} = await getVoiceConfig();
      if (id !== reading.current) return;
      reader.current = createReadback(prompts.map(tr).join(". "), state => setSpeaking(state === "playing"),
        setError, tts_mode, globalThis, i18n.resolvedLanguage);
      reader.current.play();
    } catch (e) { setError(e.message); }
  }
  const pending = useRef(false);
  const formHeading = useRef(null);
  const update = event => setForm(previous => ({
    ...previous,
    [event.target.name]: event.target.value
  }));
  async function submit(event) {
    event.preventDefault();
    if (pending.current) return;
    if (imageError) return;
    setError("");
    if (!form.patient_id.trim() || !form.description.trim() || !form.age_range || form.duration_days === "" || !Number.isSafeInteger(Number(form.duration_days)) || Number(form.duration_days) < 0 || questions.some(([key]) => typeof form.answers[key] !== "boolean" && form.answers[key] !== null)) {
      setError("Complete the case information and review every symptom answer. Duration must be a whole number of days.");
      return;
    }
    if (method === "VOICE" && (!voiceSession || (review && !confirmed))) {
      setError("Review the transcript, extract answers, then confirm the current questionnaire.");
      return;
    }
    if (!review) {
      setReview(true);
      return;
    }
    pending.current = true;
    setLoading(true);
    setStage(image ? "uploading" : "questionnaire");
    try {
      let payload = {
        patient_id: form.patient_id.trim(),
        age_range: form.age_range,
        symptoms: normalize(form)
      };
      if (method === "VOICE") {
        const proof = await confirmVoice(voiceSession, payload);
        payload = {
          ...payload,
          input_method: "VOICE",
          voice_token: proof.voice_token
        };
      }
      setResult(await submitScreening(payload, image, setStage));
      window.dispatchEvent(new Event("clinsure-saved"));
    } catch (failure) {
      setError(failure.message);
    } finally {
      pending.current = false;
      setLoading(false);
    }
  }
  return <section id="questionnaire" className="questionnaire-section" aria-labelledby="questionnaire-title">
      <div className="section-heading">
        <div>
          <div className="eyebrow">{tr("YOUR SCREENING")}</div>
          <h2 id="questionnaire-title" ref={formHeading} tabIndex={-1}>{tr("Start a screening")}</h2>
        </div>

      </div>
      <p className="section-description">{tr("Tell us about your symptoms. Review your answers before continuing. Use fictional information for this demonstration.")}</p>
      <ScreeningProgress result={result} stage={stage} loading={loading} error={error} image={Boolean(image)} />
      {tr(result ? <ScreeningResult result={result} onEdit={() => {
      setResult(null);
      setStage("");
      setError("");
      setConfirmed(false);
      setReview(false);
      formHeading.current?.focus();
    }} onReset={() => {
      setResult(null);
      setStage("");
      setForm(emptyForm());
      setMethod("TYPED");
      setVoiceSession(null);
      setConfirmed(false);
      setReview(false);
      setImage(null);
      setImageError("");
      setError("");
      formHeading.current?.focus();
    }} /> : <form className="questionnaire-form" onSubmit={submit} onChangeCapture={e => { if (e.target.type !== "checkbox") {setConfirmed(false);setReview(false);} }} aria-busy={loading}>
          <div className="input-method" aria-label={tr("Symptom input method")}>
            <button type="button" className="secondary-button" disabled={loading || method === "TYPED"} aria-pressed={method === "TYPED"} onClick={() => {
          setMethod("TYPED");
          setVoiceSession(null);
          setConfirmed(false);
      setReview(false);
          setForm(emptyForm());
        }}>{tr("Type Symptoms")}</button>
            <button type="button" className="secondary-button" disabled={loading || method === "VOICE"} aria-pressed={method === "VOICE"} onClick={() => {
          setMethod("VOICE");
          setVoiceSession(null);
          setConfirmed(false);
      setReview(false);
        }}>{tr("Speak Symptoms")}</button>
          </div>
          {method === "VOICE" && <button type="button" disabled={loading} className="secondary-button"
            onClick={speaking ? stopQuestions : readQuestions}>{tr(speaking ? "Stop" : "Read questions aloud")}</button>}
          {tr(method === "VOICE" && <VoiceInput recorderFactory={recorderFactory} disabled={loading} onTyped={() => {
        setMethod("TYPED");
        setVoiceSession(null);
        setConfirmed(false);
      setReview(false);
        setForm(emptyForm());
      }} onInvalidate={() => {
        stopQuestions();
        setVoiceSession(null);
        setConfirmed(false);
      setReview(false);
      }} onCandidate={(candidate, session) => {
        const {
          duration_days,
          ...answers
        } = candidate;
        setForm(previous => ({
          ...previous,
          description: previous.description || tr("User-reviewed voice questionnaire"),
          duration_days: duration_days ?? "",
          answers
        }));
        setVoiceSession(session);
        setConfirmed(false);
      setReview(false);
      }} />)}
          <fieldset disabled={loading} className="case-fields">
            <legend>{tr("1. Case information")}</legend>
            <div className="case-grid">
              <label>{tr("Patient / case ID")}<input name="patient_id" value={form.patient_id} onChange={update} required maxLength={128} placeholder={tr("e.g. demo-001")} autoComplete="off" />
              </label>
              <label>{tr("Age range")}<select name="age_range" value={form.age_range} onChange={update} required>
                  <option value="">{tr("Choose an age range")}</option>
                  <option value="0-17">{tr("Under 18")}</option>
                  <option value="18-64">18–64</option>
                  <option value="65+">{tr("65 or older")}</option>
                </select>
              </label>
              <label>{tr("Symptom duration (days)")}<input name="duration_days" type="number" min="0" step="1" value={form.duration_days} onChange={update} required placeholder={tr("0 for less than a day")} />
              </label>
            </div>
            <h3>{tr("Main concern")}</h3>
            <div className="case-grid">
              {context("body_area","Which body area is affected?")}
              {context("onset","When did it start?")}
            </div>
            <label>{tr("Describe the symptoms")}<textarea name="description" value={form.description} onChange={update} required maxLength={4000} rows={3} placeholder={tr("Briefly describe what you have noticed.")} />
            </label>
          </fieldset>
          <fieldset disabled={loading} className="symptom-fields">
            <legend>2. {tr(method === "VOICE" ? "We understood · review and edit every answer" : "Symptoms")}</legend>
            <p>
              {tr(method === "VOICE" ? "Unknown answers remain missing information and can require human review. Correct any mistakes; never guess an answer." : "Answer every question. No answer is selected for you. If you cannot answer reliably, seek a healthcare professional’s review.")}
            </p>
            <p role="status">{tr("Unanswered")} · {remaining} / {questions.length}</p>
            <progress value={questions.length-remaining} max={questions.length} aria-label={tr("Symptoms")} />
            <div className="question-grid">
              {tr(questions.map(([key, label], index) => <fieldset className="symptom-question" key={key}>
                  <legend>
                    <span>{tr(String(index + 1).padStart(2, "0"))}</span> {tr(label)}
                  </legend>
                  <div className="answer-options">
                    {tr([[true, "Yes"], [false, "No"], [null, "Unknown"]].map(([value, text]) => <label key={text}>
                        <input type="radio" name={key} required checked={form.answers[key] === value} onChange={() => setForm(previous => ({
                  ...previous,
                  answers: {
                    ...previous.answers,
                    [key]: value
                  }
                }))} />
                        {tr(text)}
                      </label>))}
                  </div>
                </fieldset>))}
            </div>
          </fieldset>
          <fieldset className="case-fields" disabled={loading}>
            <legend>{tr("Additional information")}</legend>
            <div className="case-grid">
              {visible.severity && selection("pain_severity","How strong is the pain?",[["mild","Mild"],["moderate","Moderate"],["severe","Severe"]])}
              {visible.detail && context("follow_up_detail","What changed and when?",300)}
              {selection("previous_episode","Has this happened before?",binary)}
              {selection("prior_care","Have you received care for this?",binary)}
            </div>
            {context("additional_concerns","Any other concerns?",500)}
          </fieldset>
          <ImageUpload file={image} error={imageError} onChange={setImage} onError={setImageError} disabled={loading} />
          {review && <section className="intake-review" aria-live="polite">
            <h3 ref={reviewHeading} tabIndex={-1}>{tr("Review answers")}</h3>
            <p>{form.description} · {form.duration_days} {tr("days")}</p>
            <p>{form.age_range} · {form.body_area || tr("Unknown")} · {form.onset || tr("Unknown")}</p>
            {visible.severity && <p>{tr("How strong is the pain?")} {tr(({mild:"Mild",moderate:"Moderate",severe:"Severe"})[form.pain_severity] || "Unknown")}</p>}
            {visible.detail && <p>{tr("What changed and when?")} {form.follow_up_detail || tr("Unknown")}</p>}
            {[[form.previous_episode,"Has this happened before?"],[form.prior_care,"Have you received care for this?"]].map(([val,label]) =>
              <p key={label}>{tr(label)} {tr(val === "yes" ? "Yes" : val === "no" ? "No" : "Unknown")}</p>)}
            <p>{tr("Any other concerns?")} {form.additional_concerns || tr("Unknown")}</p>
            {questions.map(([key,label]) => <p key={key}>{tr(label)} <strong>{tr(form.answers[key] === true ? "Yes" : form.answers[key] === false ? "No" : "Unknown")}</strong></p>)}
            <button type="button" className="secondary-button" onClick={() => {setReview(false);setConfirmed(false);formHeading.current?.focus();}}>{tr("Edit answers")}</button>
          </section>}
          {tr(review && method === "VOICE" && <label className="voice-confirm"><input type="checkbox" checked={confirmed} disabled={loading || !voiceSession} onChange={e => setConfirmed(e.target.checked)} />{tr("I reviewed the transcript and every answer above, and corrected mistakes. I confirm these answers for screening.")}</label>)}
          {tr(error && <div className="form-error" role="alert">
              {tr(error)}
            </div>)}
          <div className="form-actions">
            <button className="submit-button" disabled={loading || Boolean(imageError) || method === "VOICE" && ((review && !confirmed) || !voiceSession)} type="submit">
              {tr(loading ? "Submitting screening…" : !review ? "Review answers" : method === "VOICE" ? "Confirm & Continue" : "View referral guidance")}
            </button>
            <span role="status">
              {tr(loading ? {
            uploading: "Uploading image…",
            quality_checking: "Checking image quality…",
            quality_passed: "Photo accepted. Preparing analysis…",
            model_analyzing: "Analyzing your photo…",
            model_demo: "Preparing fake demo output. No real model is running.",
            questionnaire: "Submitting questionnaire…"
          }[stage] : "Your answers help determine the next step.")}
            </span>
          </div>
        </form>)}
    </section>;
}
