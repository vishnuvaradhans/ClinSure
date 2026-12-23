import test from "node:test";
import assert from "node:assert/strict";
import {encodeWav,startRecorder,transcribeAudio,confirmVoice,extractSymptoms} from "./voice.js";
import {createReadback} from "./textToSpeech.js";

test("WAV payload is mono PCM16 16kHz and capped at 30 seconds",async()=>{
  const blob=encodeWav(new Float32Array(48000*31).fill(.5),48000);
  const view=new DataView(await blob.arrayBuffer());
  assert.equal(blob.size,960044);assert.equal(view.getUint32(24,true),16000);assert.equal(view.getUint16(22,true),1);
  assert.equal(view.getInt16(44,true),16384);
});

test("STT failures cannot turn into a candidate transcript",async()=>{
  const previous=globalThis.fetch;
  try{for(const body of [null,{success:false,error:"STT_TIMEOUT",session_id:null}]){
    globalThis.fetch=async()=>new Response(JSON.stringify(body),{status:200});
    await assert.rejects(transcribeAudio(new Blob(),"en"),/reliably transcribe|took too long/);
  }}finally{globalThis.fetch=previous;}
});

test("voice APIs send edits and explicitly confirmed current answers",async()=>{
  const previous=globalThis.fetch;const calls=[];
  globalThis.fetch=async(url,options)=>{calls.push([url,JSON.parse(options.body)]);return new Response(JSON.stringify(url.endsWith("/extract") ? {candidate:validCandidate()} : {voice_token:"proof"}),{status:200});};
  try{
    await extractSymptoms("session","Corrected transcript");
    const questionnaire={symptoms:{bleeding:true,fever:null}};
    await confirmVoice("session",questionnaire);
    assert.equal(calls[0][1].transcript,"Corrected transcript");
    assert.deepEqual(calls[1][1],{session_id:"session",confirmed:true,questionnaire});
  }finally{globalThis.fetch=previous;}
});

function audioEnvironment(fail=false){
  const state={stops:0,closes:0,node:null};
  class Context{
    sampleRate=16000;state="running";destination={};
    audioWorklet={addModule:async()=>{if(fail)throw new Error("worklet failed");}};
    async resume(){} createMediaStreamSource(){return {connect(){},disconnect(){}};}
    async close(){state.closes++;this.state="closed";}
  }
  class Node{port={};constructor(){state.node=this;}connect(){}disconnect(){}}
  return {state,env:{navigator:{mediaDevices:{getUserMedia:async()=>({getTracks:()=>[{stop:()=>state.stops++}]})}},AudioContext:Context,AudioWorkletNode:Node}};
}

test("recorder releases microphone on stop and makes playable bounded WAV",async()=>{
  const {env,state}=audioEnvironment();const recorder=await startRecorder(()=>{},env);
  state.node.port.onmessage({data:new Float32Array(16000).fill(.1)});
  const blob=recorder.stop();recorder.cancel();
  assert.equal(blob.size,32044);assert.equal(state.stops,1);assert.equal(state.closes,1);
});

test("worklet startup failure still releases microphone",async()=>{
  const {env,state}=audioEnvironment(true);
  await assert.rejects(startRecorder(()=>{},env),/worklet failed/);
  assert.equal(state.stops,1);assert.equal(state.closes,1);
});

test("duration cap invokes automatic stop and cancel drops chunks",async()=>{
  const {env,state}=audioEnvironment();let recorder,limits=0;
  recorder=await startRecorder(()=>{limits++;recorder.cancel();},env);
  state.node.port.onmessage({data:new Float32Array(16000*31)});
  assert.equal(limits,1);assert.equal(state.stops,1);
});

test("missing microphone support fails with typed fallback",async()=>{
  await assert.rejects(startRecorder(()=>{},{}),/questionnaire/);
});

function speechEnvironment(){
  const calls=[];let spoken;
  return {calls,get spoken(){return spoken;},env:{SpeechSynthesisUtterance:class{constructor(text){this.text=text;}},speechSynthesis:{getVoices:()=>[],speak:u=>{spoken=u;calls.push("speak");},cancel:()=>calls.push("cancel"),pause:()=>calls.push("pause"),resume:()=>calls.push("resume")}}};
}

test("TTS speaks exact referral only on explicit play, supports pause resume stop replay",()=>{
  const fixture=speechEnvironment(),states=[];
  const message="Prompt medical evaluation is recommended.";
  const player=createReadback(message,s=>states.push(s),assert.fail,"browser",fixture.env);
  assert.equal(fixture.calls.length,0);
  player.play();assert.equal(fixture.spoken.text,message);
  player.pause();player.resume();player.stop();player.play();
  assert.deepEqual(fixture.calls,["speak","pause","resume","cancel","speak"]);
  assert.equal(fixture.spoken.text,message);
});

test("TTS failure reports error without mutating or suppressing written referral",()=>{
  const fixture=speechEnvironment(),errors=[];
  const result=Object.freeze({message:"Prompt medical evaluation is recommended."});
  const player=createReadback(result.message,()=>{},e=>errors.push(e),"browser",fixture.env);
  player.play();fixture.spoken.onerror();
  assert.match(errors[0],/written result is still available/);
  assert.equal(result.message,"Prompt medical evaluation is recommended.");
});

test("mock and disabled TTS do not silently produce real speech",()=>{
  const fixture=speechEnvironment(),states=[],errors=[];
  createReadback("message",s=>states.push(s),e=>errors.push(e),"mock",fixture.env).play();
  createReadback("message",s=>states.push(s),e=>errors.push(e),"disabled",fixture.env).play();
  assert.equal(fixture.calls.length,0);assert.ok(states.includes("mock"));assert.match(errors[0],/unavailable/);
});

function validCandidate(){return {duration_days:null,pain:null,worsening_pain:null,swelling:null,redness:null,spreading_redness:null,fever:false,bleeding:null,discharge:null,numbness:null,recent_injury:null,worsening_over_time:null};}
test("malformed or incomplete extraction responses cannot prefill the questionnaire",async()=>{
  const previous=globalThis.fetch;
  try{
    for(const candidate of [{},{...validCandidate(),fever:"false"},{...validCandidate(),diagnosis:"unsupported"},{...validCandidate(),duration_days:true}]){
      globalThis.fetch=async()=>new Response(JSON.stringify({candidate}),{status:200});
      await assert.rejects(extractSymptoms("session","text"),/could not be validated/);
    }
    globalThis.fetch=async()=>new Response(JSON.stringify({candidate:validCandidate()}),{status:200});
    assert.equal((await extractSymptoms("session","text")).candidate.pain,null);
  }finally{globalThis.fetch=previous;}
});


test("silent recording has actionable playback and microphone guidance",async()=>{
  const previous=globalThis.fetch;
  globalThis.fetch=async()=>new Response(JSON.stringify({success:false,error:"TRANSCRIPT_UNCLEAR"}),{status:200});
  try{await assert.rejects(transcribeAudio(new Blob(),"en"),/Listen to your recording.*check the microphone/);}finally{globalThis.fetch=previous;}
});
test("permission denial closes audio context and never starts capture",async()=>{
  const {env,state}=audioEnvironment();env.navigator.mediaDevices.getUserMedia=async()=>{throw new Error("permission denied");};
  await assert.rejects(startRecorder(()=>{},env),/permission denied/);
  assert.equal(state.closes,1);assert.equal(state.node,null);
});
test("capture reports microphone levels without storing another recording",async()=>{
  const {env,state}=audioEnvironment(),levels=[];
  const recorder=await startRecorder(()=>{},env,v=>levels.push(v));
  state.node.port.onmessage({data:new Float32Array(128).fill(.25)});
  assert.deepEqual(levels,[.25]);recorder.cancel();
});
