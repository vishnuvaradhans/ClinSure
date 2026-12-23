import { request } from "./api.js";

export const getVoiceConfig = () => request("/api/voice/config");
const post = (path, body) => request(`/api/voice/${path}`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
export async function transcribeAudio(blob, language) {
  const result = await request(`/api/voice/transcribe?language=${encodeURIComponent(language)}`, { method: "POST", headers: { "Content-Type": "audio/wav" }, body: blob }, 100000);
  if (result?.success !== true || result.error !== null || typeof result.is_mock !== "boolean" || typeof result.transcript !== "string" || !result.transcript.trim() || typeof result.session_id !== "string") {
    const help = {
      TRANSCRIPT_UNCLEAR: "No clear speech was detected. Listen to your recording below. If it is quiet or silent, check the microphone, move closer and record again.",
      AUDIO_TOO_SHORT: "The recording is too short. Record a few seconds of clear speech and try again.",
      AUDIO_UNREADABLE: "The recording could not be read. Record again or use the questionnaire.",
      STT_BUSY: "Transcription is busy. Your recording is kept; retry shortly or use the questionnaire.",
      STT_TIMEOUT: "Transcription took too long. Retry with a shorter recording or use the questionnaire.",
      STT_UNAVAILABLE: "Transcription is unavailable. Your recording is kept; retry when the service is ready or use the questionnaire.",
    };
    throw new Error(help[result?.error] || "We couldn't reliably transcribe the recording. Record again or use the questionnaire.");
  }
  return result;
}
const symptomKeys = ["pain","worsening_pain","swelling","redness","spreading_redness","fever","bleeding","discharge","numbness","recent_injury","worsening_over_time"];
export async function extractSymptoms(session_id, transcript) {
  const result = await post("extract", {session_id, transcript});
  const candidate = result?.candidate;
  if (!candidate || Object.keys(candidate).length !== 12 || !Object.hasOwn(candidate,"duration_days") ||
      !(candidate.duration_days === null || (Number.isSafeInteger(candidate.duration_days) && candidate.duration_days >= 0 && candidate.duration_days <= 36500)) ||
      symptomKeys.some(key => !Object.hasOwn(candidate,key) || !(candidate[key] === null || typeof candidate[key] === "boolean"))) {
    throw new Error("The extracted answers could not be validated. Edit the transcript and retry, or use the questionnaire.");
  }
  return result;
}
export const confirmVoice = (session_id, questionnaire) => post("confirm", { session_id, questionnaire, confirmed: true });

// Fixed mono PCM16 format: at most 960,044 bytes for 30 seconds.
export function encodeWav(samples, sampleRate) {
  const length = Math.min(480000, Math.floor(samples.length * 16000 / sampleRate));
  const buffer = new ArrayBuffer(44 + length * 2), view = new DataView(buffer);
  const text = (offset, value) => [...value].forEach((c, i) => view.setUint8(offset+i, c.charCodeAt(0)));
  text(0,"RIFF"); view.setUint32(4,36+length*2,true); text(8,"WAVE"); text(12,"fmt ");
  view.setUint32(16,16,true); view.setUint16(20,1,true); view.setUint16(22,1,true);
  view.setUint32(24,16000,true); view.setUint32(28,32000,true); view.setUint16(32,2,true); view.setUint16(34,16,true);
  text(36,"data"); view.setUint32(40,length*2,true);
  for(let i=0;i<length;i++) {
    // Average source samples when downsampling, reducing high-frequency aliasing.
    const start=Math.floor(i*sampleRate/16000), end=Math.max(start+1,Math.floor((i+1)*sampleRate/16000));
    let sum=0; for(let j=start;j<Math.min(end,samples.length);j++) sum+=samples[j];
    const value=Math.max(-1,Math.min(1,sum/(end-start)));
    view.setInt16(44+i*2, Math.round(value*(value<0?32768:32767)),true);
  }
  return new Blob([buffer], {type:"audio/wav"});
}

export async function startRecorder(onLimit, env = globalThis, onLevel = () => {}) {
  if (!env.navigator?.mediaDevices?.getUserMedia || !env.AudioContext || !env.AudioWorkletNode) throw new Error("Microphone recording needs a supported browser on HTTPS or localhost. You can use the questionnaire.");
  let stream, context, node, source, timer, closed=false, count=0, lastLevel=0;
  const chunks=[];
  const dispose=()=>{
    if(closed)return; closed=true; clearTimeout(timer);
    stream?.getTracks().forEach(t=>t.stop()); node?.disconnect(); source?.disconnect();
    if(context && context.state!=="closed") context.close().catch(()=>{});
  };
  try {
    // Resume within the click gesture and use the device's native capture rate.
    // encodeWav resamples afterward; forcing 16 kHz can fail on some microphones.
    context=new env.AudioContext();
    await context.resume();
    stream=await env.navigator.mediaDevices.getUserMedia({audio:{channelCount:1,echoCancellation:true},video:false});
    await context.audioWorklet.addModule("/voice-recorder.js");
    if(context.state !== "running") throw new Error("Audio capture is suspended. Try recording again.");
    source=context.createMediaStreamSource(stream); node=new env.AudioWorkletNode(context,"voice-recorder");
    node.port.onmessage=({data})=>{
      if(closed)return;
      const chunk=data.slice(0, Math.max(0,Math.floor(context.sampleRate*30)-count));
      chunks.push(chunk); count+=chunk.length;
      if(Date.now()-lastLevel>=200){
        let peak=0;for(const sample of chunk)peak=Math.max(peak,Math.abs(sample));
        onLevel(peak);lastLevel=Date.now();
      }
      if(count>=context.sampleRate*30) onLimit();
    };
    source.connect(node); node.connect(context.destination);
    timer=setTimeout(onLimit,30000);
    return { stop(){const rate=context.sampleRate; dispose(); const samples=new Float32Array(count); let offset=0; for(const chunk of chunks){samples.set(chunk,offset);offset+=chunk.length;} chunks.length=0; return encodeWav(samples,rate);}, cancel(){dispose();chunks.length=0;} };
  } catch(error) { dispose(); throw error; }
}
