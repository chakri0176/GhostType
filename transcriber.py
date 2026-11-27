"""Local speech-to-text using faster-whisper (runs fully offline)."""
import numpy as np
from faster_whisper import WhisperModel


class Transcriber:
    def __init__(self, model_size: str = "small", device: str = "cpu", compute_type: str = "int8"):
        """
        model_size:   tiny, base, small, medium, large-v3 (bigger = more accurate, slower)
        device:       "cpu" or "cuda"
        compute_type: "int8" (fastest on CPU), "float16" (good on GPU), "float32"
        """
        print(f"[transcriber] loading '{model_size}' model on {device} ({compute_type})...")
        self.model = WhisperModel(model_size, device=device, compute_type=compute_type)
        print("[transcriber] model ready")

    def transcribe(self, audio: np.ndarray) -> str:
        if audio.size == 0:
            return ""
        segments, _info = self.model.transcribe(
            audio,
            language="en",     # set to None for auto-detect
            vad_filter=True,   # trims silence, reduces hallucination on quiet clips
            beam_size=5,
        )
        return " ".join(seg.text.strip() for seg in segments).strip()
