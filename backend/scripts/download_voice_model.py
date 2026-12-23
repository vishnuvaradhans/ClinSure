"""Explicit one-time download. Runtime transcription never downloads models."""
from huggingface_hub import snapshot_download

if __name__ == "__main__":
    print(snapshot_download("openai/whisper-tiny", revision="169d4a4341b33bc18d8881c4b69c2e104e1cc0af",
        allow_patterns=["*.json", "*.txt", "*.safetensors"]))
