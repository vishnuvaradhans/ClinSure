// Development-only integration harness. Never requests a physical microphone.
import React from "react";
import {createRoot} from "react-dom/client";
import Questionnaire from "../src/pages/Questionnaire.jsx";
import {startRecorder} from "../src/services/voice.js";
import "../src/styles.css";
import "../src/theme.css";
if (!import.meta.env.DEV) throw new Error("Development harness only");
async function syntheticRecorder(onLimit, _env, onLevel) {
  const context=new AudioContext({sampleRate:16000});
  const response=await fetch("/tests/synthetic-voice.wav");
  if(!response.ok){await context.close();throw new Error("Generate the synthetic fixture first");}
  const source=context.createBufferSource();source.buffer=await context.decodeAudioData(await response.arrayBuffer());
  const destination=context.createMediaStreamDestination();source.connect(destination);
  const recorder=await startRecorder(onLimit,{AudioContext,AudioWorkletNode,navigator:{mediaDevices:{getUserMedia:async()=>destination.stream}}},onLevel);
  source.start();
  const cleanup=()=>{source.stop();source.disconnect();context.close();};
  return {stop(){const blob=recorder.stop();cleanup();return blob;},cancel(){recorder.cancel();cleanup();}};
}
createRoot(document.getElementById("root")).render(<main className="app-shell"><p role="status">SYNTHETIC AUDIO QA · No physical microphone. Real AudioWorklet, real STT, production questionnaire.</p><Questionnaire recorderFactory={syntheticRecorder}/></main>);
