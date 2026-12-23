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
import {questions, normalize} from "../services/questionnaire.js";

export default function Questionnaire({recorderFactory,initialMethod="TYPED"}) {
  const {tr,i18n} = usePatientText();
  const [answers,setAnswers] = useState({});
  const [note,setNote] = useState("");
  const [method,setMethod] = useState(initialMethod);
  const [voiceSession,setVoiceSession] = useState(null);
  const [review,setReview] = useState(false);
  const [confirmed,setConfirmed] = useState(false);
  const [image,setImage] = useState(null);
  const [imageError,setImageError] = useState("");
  const [result,setResult] = useState(null);
  const [stage,setStage] = useState("");
  const [error,setError] = useState("");
  const [loading,setLoading] = useState(false);
  const pending = useRef(false);
  const heading = useRef(null);
  const voice = method === "VOICE";
  const remaining = questions.filter(([key]) => answers[key] == null).length;
  const ready = !loading && !imageError && (!voice || voiceSession);

  function invalidate() {
    setConfirmed(false);
    setReview(false);
    setError("");
  }
  function switchMethod(next) {
    if (pending.current) return;
    invalidate();
    setMethod(next);
    setVoiceSession(null);
    setAnswers({});
    stopQuestions();
  }
  useEffect(() => {
    if (initialMethod !== method && !result) switchMethod(initialMethod);
  }, [initialMethod]);
  useEffect(() => {if (review) heading.current?.focus();}, [review]);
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
    const prompts = questions.map(([,label]) => label);
    try {
      const {tts_mode} = await getVoiceConfig();
      if (id !== reading.current) return;
      reader.current = createReadback(prompts.map(tr).join(". "), state => setSpeaking(state === "playing"),
        setError, tts_mode, globalThis, i18n.resolvedLanguage);
      reader.current.play();
    } catch (e) { setError(e.message); }
  }

  async function submit(event) {
    event.preventDefault();
    if (!ready || pending.current) return;
    if (!review) {
      stopQuestions();
      setReview(true);
      return;
    }
    if (!confirmed) return;
    pending.current = true;
    setLoading(true);
    setError("");
    setStage(image ? "uploading" : "questionnaire");
    try {
      let payload = {questionnaire:"skin-v1", confirmed:true, symptoms:normalize(answers,note)};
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

  function edit() {
    invalidate();
    setResult(null);
    setStage("");
    heading.current?.focus();
  }
  function reset() {
    edit();
    switchMethod(initialMethod);
    setNote("");
    setImage(null);
    setImageError("");
  }

  return <section id="questionnaire" className="questionnaire-section" aria-labelledby="skin-heading">
    <h2 ref={heading} id="skin-heading" tabIndex={-1}>{tr(review && !result ? "Review answers" : "Skin spot screening")}</h2>
    {(loading || result) && <ScreeningProgress result={result} stage={stage} loading={loading} error={error} image={Boolean(image)}/>}
    {result ? <ScreeningResult result={result} onEdit={edit} onReset={reset}/> :
      <form className="questionnaire-form" onSubmit={submit} aria-busy={loading}>
        <div hidden={review}>
          <ImageUpload file={image} error={imageError} onChange={setImage} onError={setImageError} disabled={loading}/>
          <div className="input-method" role="group" aria-label={tr("Symptom input method")}>
            {["TYPED","VOICE"].map(m => <button key={m} type="button" className="secondary-button"
              aria-pressed={method===m} disabled={loading || method===m} onClick={()=>switchMethod(m)}>
              {tr(m==="VOICE" ? "Speak Symptoms" : "Type Symptoms")}</button>)}
          </div>
          {voice && <>
            <button type="button" className="secondary-button" onClick={speaking ? stopQuestions : readQuestions}>
              {tr(speaking ? "Stop" : "Read questions aloud")}</button>
            <VoiceInput recorderFactory={recorderFactory} disabled={loading || review} onTyped={()=>switchMethod("TYPED")}
              onInvalidate={()=>{stopQuestions();invalidate();setVoiceSession(null);setAnswers({});}}
              onCandidate={(candidate,session)=>{invalidate();setAnswers(candidate);setVoiceSession(session);}}/>
          </>}
          <div className="skin-grid">
            {questions.map(([key,label,choices],i)=>
              <fieldset className="skin-question" key={key}>
                <legend><span>{i+1}</span> {tr(label)}</legend>
                <div className="skin-pills">
                  {choices.map(([value,text])=><label key={text}>
                    <input type="radio" name={key} checked={answers[key]===value}
                      onChange={()=>setAnswers(prev=>({...prev,[key]:value}))}/>
                    <span>{tr(text)}</span>
                  </label>)}
                </div>
              </fieldset>)}
          </div>
          <details className="skin-note"><summary>{tr("Prior spot or new trigger?")} · {tr("Optional")}</summary>
            <label>{tr("Medicine, bite, chemical or past episode")}
              <textarea rows={2} maxLength={500} value={note} onChange={e=>setNote(e.target.value)}/>
            </label>
          </details>
        </div>
        {review && <section className="intake-review">
          {questions.map(([key,label,choices])=><p key={key}>{tr(label)} <strong>
            {tr(choices.find(([value])=>value===answers[key])?.[1] ?? "Not sure")}
          </strong></p>)}
          {note.trim() && <p>{note}</p>}
          {image && <p>{tr("Optional photo")} · {image.name}</p>}
          <button type="button" disabled={loading} className="secondary-button" onClick={edit}>{tr("Edit answers")}</button>
          <label className="voice-confirm"><input type="checkbox" checked={confirmed} disabled={loading}
            onChange={e=>setConfirmed(e.target.checked)}/>{tr(voice ? "I reviewed the transcript and every answer above, and corrected mistakes. I confirm these answers for screening." : "I have reviewed and confirm these answers.")}</label>
        </section>}
        <p role="status">{tr("Unanswered or unsure")} · {remaining} / {questions.length}</p>
        {error && <div role="alert" className="form-error">{tr(error)}</div>}
        <button type="submit" className="submit-button" disabled={!ready || (review && !confirmed)}>
          {tr(loading ? "Submitting screening…" : review ? "View referral guidance" : "Review answers")}
        </button>
      </form>}
  </section>;
}
