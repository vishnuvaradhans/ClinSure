import { usePatientText } from "../i18n.js";
import { useEffect, useRef, useState } from "react";
import { getVoiceConfig } from "../services/voice.js";
import { createReadback } from "../services/textToSpeech.js";
import "./voice.css";
export default function ReadAloud({
  message,
  language = "en"
}) {
  const {
    tr,
    i18n
  } = usePatientText();
  const [mode, setMode] = useState(null),
    [state, setState] = useState("idle"),
    [error, setError] = useState("");
  const player = useRef(null);
  useEffect(() => {
    let active = true;
    getVoiceConfig().then(c => {
      if (active) setMode(c.tts_mode);
    }).catch(() => {
      if (active) setError("Read-aloud configuration unavailable. The written result remains available.");
    });
    return () => {
      active = false;
    };
  }, []);
  useEffect(() => {
    if (!mode) return;
    player.current = createReadback(message, setState, setError, mode, globalThis, language);
    return () => {
      player.current?.stop();
      player.current = null;
    };
  }, [message, mode, language]);
  return <div className="read-aloud" aria-label={tr("Read referral aloud")}>
    <button type="button" className="secondary-button" disabled={!mode} onClick={() => {
      setError("");
      player.current?.play();
    }}>{tr("Read Aloud / Replay")}</button>
    {tr(state === "playing" && <button type="button" className="secondary-button" onClick={() => player.current.pause()}>{tr("Pause")}</button>)}
    {tr(state === "paused" && <button type="button" className="secondary-button" onClick={() => player.current.resume()}>{tr("Resume")}</button>)}
    {tr(["playing", "paused"].includes(state) && <button type="button" className="secondary-button" onClick={() => player.current.stop()}>{tr("Stop")}</button>)}
    <span role="status">{tr(state === "mock" ? "DEMO TTS · No speech generated" : state === "playing" ? "Reading the exact written message…" : state === "paused" ? "Paused" : "Plays the displayed message only when you choose.")}</span>
    {tr(error && <p role="alert">{tr(error)}</p>)}
  </div>;
}
