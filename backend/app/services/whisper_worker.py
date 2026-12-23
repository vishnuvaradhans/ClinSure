"""Isolated local Whisper inference. Audio only crosses stdin, never disk."""
import io
import json
import sys
import wave

def main():
    import numpy as np
    import torch
    from transformers import WhisperProcessor, WhisperForConditionalGeneration
    torch.set_num_threads(2)
    model_id, revision, language = sys.argv[1:4]
    options = dict(revision=revision, local_files_only=True, trust_remote_code=False)
    processor = WhisperProcessor.from_pretrained(model_id, **options)
    model = WhisperForConditionalGeneration.from_pretrained(model_id, use_safetensors=True, **options).eval()
    with wave.open(io.BytesIO(sys.stdin.buffer.read()), "rb") as wav:
        audio = np.frombuffer(wav.readframes(wav.getnframes()), dtype="<i2").astype(np.float32) / 32768
    inputs = processor(audio, sampling_rate=16000, return_tensors="pt", return_attention_mask=True)
    with torch.inference_mode():
        language_id = int(model.detect_language(input_features=inputs.input_features)[0])
        tokens = model.generate(**inputs, task="transcribe", language=None if language == "auto" else language, max_new_tokens=225)
    text = processor.batch_decode(tokens, skip_special_tokens=True)[0].strip()
    # Independent acoustic detection, not the user's language hint.
    detected = processor.tokenizer.convert_ids_to_tokens(language_id)[2:-2]
    print(json.dumps({"success": bool(text), "transcript": text, "language": detected, "error": None if text else "TRANSCRIPT_UNCLEAR", "is_mock": False}))

if __name__ == "__main__": main()
