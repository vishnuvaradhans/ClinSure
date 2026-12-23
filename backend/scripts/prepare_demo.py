"""Add final fictional demo cases without deleting existing records.
Run from backend: python -m scripts.prepare_demo --mode local --voice-audio ../frontend/tests/synthetic-voice.wav
Default --mode mock is explicit; no provider fallback is permitted.
"""
import argparse
from io import BytesIO
import math
import os
from pathlib import Path
import struct
import wave
from uuid import NAMESPACE_URL, uuid5
from PIL import Image
from app.models.screening import ScreeningRequest, Symptoms
from app.services import speech_to_text, symptom_extractor, voice_sessions
from app.services.case_store import StoreError, get_case, initialize, save_result, save_voice_attempt
from app.services.demo_seed import seed_demo
from app.services.screening import receive_screening
from app.services.triage_engine import SIGNAL_CODES


def questionnaire(**answers):
    return ScreeningRequest(patient_id="fictional-final-demo", age_range="18-64",
        symptoms=Symptoms(description="Fictional engineering demo only", duration_days=3,
            **{**dict.fromkeys(SIGNAL_CODES, False), **answers}))


def demo_image():
    image=Image.new("RGB",(512,512))
    image.putdata([(70,70,70) if (x//16+y//16)%2 else (180,180,180) for y in range(512) for x in range(512)])
    buffer=BytesIO();image.save(buffer,format="PNG")
    return buffer.getvalue()


def synthetic_tone():
    # Mock input fixture only. Not speech, and never described as real transcription.
    buffer=BytesIO()
    with wave.open(buffer,"wb") as wav:
        wav.setnchannels(1);wav.setsampwidth(2);wav.setframerate(16000)
        wav.writeframes(b"".join(struct.pack("<h",int(4000*math.sin(i*.1))) for i in range(16000)))
    return buffer.getvalue()


def prepare(mode="mock", voice_audio=None):
    if mode not in {"mock","local"}: raise ValueError("Choose local or mock explicitly")
    if mode=="local" and voice_audio is None: raise ValueError("Local demo requires a synthetic English WAV fixture via --voice-audio")
    # CLI-only configuration, restored even on failure. Never used by the HTTP server.
    keys={"ENABLE_IMAGE_MODEL":"true","MODEL_MODE":mode,"STT_MODE":mode,"SYMPTOM_EXTRACTION_MODE":"rules"}
    previous={key:os.environ.get(key) for key in keys}
    try:
        os.environ.update(keys);initialize();seed_demo()
        image=demo_image()
        scenarios=[("C · Quality-approved image",questionnaire(),image),
                   ("E · Priority preserved with image signal",questionnaire(bleeding=True),image),
                   ("F · Voice confirmation (scripted demo)",questionnaire(),None)]
        output=[]
        for title,request,pixels in scenarios:
            key=uuid5(NAMESPACE_URL,f"clinsure/phase8/{mode}/{title}")
            try:
                get_case(key)
                output.append({"scenario":title,"case_id":str(key),"mode":mode,"already_saved":True})
                continue
            except StoreError as exc:
                if exc.code!="CASE_NOT_FOUND":raise
            metadata=None
            if title.startswith("F"):
                stt=speech_to_text.transcribe(voice_audio if mode=="local" else synthetic_tone(),"en")
                save_voice_attempt(stt)
                if not stt.success: raise RuntimeError(f"STT demo failed safely: {stt.error}; no fake fallback")
                token=voice_sessions.create(stt)
                candidate=symptom_extractor.extract(stt.transcript)
                voice_sessions.extracted(token,stt.transcript,candidate)
                # Explicit scripted review fixture, not a claim that a real patient confirmed.
                answers=candidate.model_dump();duration=answers.pop("duration_days")
                request=ScreeningRequest(patient_id="fictional-scripted-voice",age_range="18-64",
                    symptoms=Symptoms(description="Scripted confirmation of fictional synthetic speech",duration_days=duration if duration is not None else 3,**answers))
                proof=voice_sessions.confirm(token,request)
                request=request.model_copy(update={"input_method":"VOICE","voice_token":proof})
                metadata=voice_sessions.verify(request)
            result=receive_screening(request,pixels,"image/png" if pixels else None)
            if pixels and not result.model_outputs.inference_success:
                raise RuntimeError(f"Image demo failed safely: {result.model_outputs.error}; no fake fallback")
            result=result.model_copy(update={"case_id":key,**({"input_metadata":metadata} if metadata else {})})
            save_result(result,is_seeded=True,scenario=f"{title} · {'FAKE MOCK PROVIDER' if mode=='mock' else 'real local model / synthetic input'}",
                note="Fictional engineering fixture. Voice confirmation is scripted. No real clinical care occurred.")
            output.append({"scenario":title,"case_id":str(key),"mode":mode,"referral":result.referral_level.value,
                "human_review":result.human_review_required,"model_success":result.model_outputs.inference_success if result.model_outputs else None})
        return output
    finally:
        for key,value in previous.items():
            if value is None:os.environ.pop(key,None)
            else:os.environ[key]=value


def main():
    import json
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode",choices=["mock","local"],default="mock")
    parser.add_argument("--voice-audio",type=Path,help="Synthetic mono 16-kHz PCM16 WAV only; never patient audio")
    args=parser.parse_args()
    if args.voice_audio and args.voice_audio.stat().st_size>speech_to_text.MAX_AUDIO_BYTES:
        parser.error("Synthetic WAV exceeds the audio limit")
    try:print(json.dumps(prepare(args.mode,args.voice_audio.read_bytes() if args.voice_audio else None),indent=2))
    except (ValueError,RuntimeError) as exc:parser.exit(1,str(exc)+"\n")

if __name__=="__main__":main()
