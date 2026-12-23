import { usePatientText } from "../i18n.js";
import { useEffect, useRef, useState } from "react";
import { getVoiceConfig, startRecorder, transcribeAudio, extractSymptoms } from "../services/voice.js";
import "./voice.css";
export default function VoiceInput({
  onCandidate,
  onInvalidate,
  onTyped,
  disabled,
  recorderFactory = startRecorder
}) {
  const {
    tr,
    i18n
  } = usePatientText();
  const [config, setConfig] = useState(null),
    [stage, setStage] = useState("idle"),
    [audio, setAudio] = useState(null);
  const [transcript, setTranscript] = useState(""),
    [session, setSession] = useState(null),
    [language, setLanguage] = useState("auto");
  const [error, setError] = useState(""),
    [mock, setMock] = useState(false),
    [seconds, setSeconds] = useState(0);
  const [level, setLevel] = useState(0),
    [preview, setPreview] = useState("");
  useEffect(() => {
    if (!audio) {
      setPreview("");
      return;
    }
    const url = URL.createObjectURL(audio);
    setPreview(url);
    return () => URL.revokeObjectURL(url);
  }, [audio]);
  const recorder = useRef(null),
    active = useRef(true),
    busy = useRef(false);
  useEffect(() => {
    active.current = true;
    getVoiceConfig().then(c => {
      if (active.current) setConfig(c);
    }).catch(() => {
      if (active.current) setError("Voice service unavailable. Retry or use the questionnaire.");
    });
    return () => {
      active.current = false;
      recorder.current?.cancel();
    };
  }, []);
  useEffect(() => {
    if (stage !== "recording") return;
    const timer = setInterval(() => setSeconds(n => Math.min(30, n + 1)), 1000);
    return () => clearInterval(timer);
  }, [stage]);
  function stop() {
    if (!recorder.current) return;
    const blob = recorder.current.stop();
    recorder.current = null;
    if (active.current) {
      setAudio(blob);
      setStage("recorded");
      busy.current = false;
    }
  }
  async function record() {
    if (busy.current || disabled) return;
    busy.current = true;
    setError("");
    onInvalidate();
    setSession(null);
    setTranscript("");
    setAudio(null);
    setMock(false);
    setSeconds(0);
    setLevel(0);
    setStage("permission");
    try {
      const value = await recorderFactory(stop, undefined, value => {
        if (active.current) setLevel(value);
      });
      if (!active.current) {
        value.cancel();
        return;
      }
      recorder.current = value;
      setStage("recording");
    } catch (e) {
      if (active.current) {
        setStage("idle");
        setError(e.name === "NotAllowedError" ? "Microphone permission was denied. Allow it in your browser or use the questionnaire." : "Microphone unavailable. Try again or use the questionnaire.");
      }
      busy.current = false;
    }
  }
  async function transcribe() {
    if (busy.current || !audio) return;
    busy.current = true;
    setError("");
    setStage("transcribing");
    try {
      const result = await transcribeAudio(audio, language);
      if (!active.current) return;
      setTranscript(result.transcript);
      setSession(result.session_id);
      setMock(result.is_mock);
      setAudio(null);
      setStage("transcript");
    } catch (e) {
      if (active.current) {
        setError(e.message);
        setStage("recorded");
      }
    } finally {
      busy.current = false;
    }
  }
  async function extract() {
    if (busy.current || !session) return;
    busy.current = true;
    onInvalidate();
    setError("");
    setStage("extracting");
    try {
      const result = await extractSymptoms(session, transcript);
      if (!active.current) return;
      onCandidate(result.candidate, session);
      setStage("review");
    } catch (e) {
      if (active.current) {
        setError(e.message);
        setStage("transcript");
      }
    } finally {
      busy.current = false;
    }
  }
  const working = ["permission", "transcribing", "extracting"].includes(stage);
  return <section className="voice-panel" aria-labelledby="voice-title">
    <div className="eyebrow">{tr("SPEAK \u2192 REVIEW \u2192 CONFIRM")}</div><h3 id="voice-title">{tr("Describe your symptoms aloud")}</h3>
    <p>{tr("Use short sentences, one symptom at a time. Up to 30 seconds. Review every answer before screening. Recording is temporary; no audio is saved by ClinSure.")}</p>
    {tr((config?.stt_mode === "mock" || mock) && <p className="demo-badge">{tr("FAKE DEMO TRANSCRIPT \xB7 Your recording is not transcribed in mock mode.")}</p>)}
    <label>{tr("Speech language")}<select value={language} disabled={working || stage === "recording" || disabled} onChange={e => setLanguage(e.target.value)}><option value="auto">{tr("Automatic / Hinglish (experimental)")}</option><option value="en">{tr("English (including Indian accents)")}</option><option value="hi">{tr("Hindi (experimental)")}</option><option value="ta">{tr("\u0BA4\u0BAE\u0BBF\u0BB4\u0BCD / Tamil (experimental)")}</option><option value="tanglish">{tr("Tanglish / Tamil + English (experimental)")}</option></select></label>
    <p className="voice-hint">{tr("Accent and mixed-language accuracy are not validated. Extraction recognizes a small English, Tamil, Tanglish and Romanized Hinglish vocabulary; fill unfamiliar or missing answers yourself.")}</p>
    {tr(["ta", "tanglish"].includes(language) && <p className="voice-hint" lang={language === "ta" ? "ta" : "en"}>{tr(language === "ta" ? "ஒரு அறிகுறியை ஒரு வாக்கியமாகச் சொல்லுங்கள். உதாரணம்: எனக்கு வீக்கம் இருக்கு. காய்ச்சல் இல்லை. மூன்று நாட்கள். பதிவைச் சரிபார்த்து, பதில்களை உறுதிப்படுத்துங்கள்." : "Use one symptom per sentence: Enakku veekkam irukku. Kaichal illa. Moonu naal. Tanglish uses automatic language detection; the transcript may contain Tamil or English script. Review and correct it before confirming.")}</p>)}
    <div className="voice-controls">
      {tr(stage === "recording" ? <button type="button" className="submit-button recording" onClick={stop}>{tr("\u25CF Stop recording \xB7")}{tr(seconds)}{tr("s / 30s")}</button> : <button type="button" className="submit-button" disabled={working || disabled} onClick={record}>{tr(audio || session ? "Record again" : "Start recording")}</button>)}
      {tr(audio && <button type="button" className="secondary-button" disabled={working || disabled} onClick={transcribe}>{tr(error ? "Retry transcription" : "Submit recording")}</button>)}
      <button type="button" className="secondary-button" disabled={disabled} onClick={onTyped}>{tr("Use Questionnaire")}</button>
    </div>
    {tr(stage === "recording" && <div className="microphone-level"><label>{tr("Microphone signal")}<meter min="0" max="1" value={Math.min(1, level * 4)} aria-label={tr("Microphone signal level")} /></label><span>{tr(level > 0.001 ? "Sound detected · keep speaking clearly" : "No sound detected · check your microphone")}</span></div>)}
    {tr(preview && <div className="recording-preview"><label>{tr("Listen before submitting")}<audio controls preload="metadata" src={preview} /></label><p>{tr("Only you hear this preview. If it is silent, record again with the correct microphone.")}</p></div>)}
    <p role="status" aria-live="polite">{tr({
        idle: "Microphone is off.",
        permission: "Waiting for microphone permission…",
        recording: "Recording now. Stop when finished.",
        recorded: "Recording ready to submit. Microphone is off.",
        transcribing: "Uploading and transcribing… This can take up to 90 seconds.",
        transcript: "Review and correct the transcript below.",
        extracting: "Extracting candidate answers…",
        review: "Review the answers below. Unknown means not reliably understood; it does not mean No."
      }[stage])}</p>
    {tr(session && <><label>{tr("Review / edit transcript")}<textarea rows={4} maxLength={4000} value={transcript} disabled={working || disabled} onChange={e => {
          setTranscript(e.target.value);
          setStage("transcript");
          onInvalidate();
        }} /></label><button type="button" className="secondary-button" disabled={working || disabled || !transcript.trim()} onClick={extract}>{tr("I reviewed the transcript \xB7 Extract answers")}</button></>)}
    {tr(error && <p className="form-error" role="alert">{tr(error)}</p>)}
  </section>;
}
