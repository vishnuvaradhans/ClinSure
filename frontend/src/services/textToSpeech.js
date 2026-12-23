// This adapter receives the exact final message; it never rewrites or translates it.
export function createReadback(message, onState, onError, mode="browser", env=globalThis, language="en") {
  let utterance=null;
  const stop=()=>{ if(utterance){utterance.onend=null;utterance.onerror=null; env.speechSynthesis?.cancel();utterance=null;} onState("idle"); };
  return {
    play(){
      stop();
      if(mode==="mock"){onState("mock");return;}
      if(mode!=="browser" || !env.speechSynthesis || !env.SpeechSynthesisUtterance){onError("Read-aloud is unavailable. Please use the written result.");return;}
      try {
        utterance=new env.SpeechSynthesisUtterance(message);
        utterance.lang=({en:"en-IN",ta:"ta-IN",hi:"hi-IN"})[language] || "en-IN";
        const voices=env.speechSynthesis.getVoices();
        const voice=voices.find(v=>v.lang===utterance.lang) || voices.find(v=>v.lang.split("-")[0]===language);
        if(language!=="en" && !voice){onError("No voice is available for this language. Please use the written result.");utterance=null;return;}
        if(voice) utterance.voice=voice;
        utterance.onend=()=>{utterance=null;onState("idle");};
        utterance.onerror=()=>{utterance=null;onState("idle");onError("Read-aloud failed. Your written result is still available.");};
        env.speechSynthesis.speak(utterance);onState("playing");
      } catch {stop();onError("Read-aloud failed. Your written result is still available.");}
    },
    pause(){env.speechSynthesis?.pause();onState("paused");},
    resume(){env.speechSynthesis?.resume();onState("playing");}, stop,
  };
}
