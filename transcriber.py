"""Local speech-to-text using faster-whisper (runs fully offline)."""
import os
import time

import numpy as np
from faster_whisper import WhisperModel


class Transcriber:
    def __init__(self, model_size: str = "small.en", device: str = "cpu",
                 compute_type: str = "int8", beam_size: int = 1,
                 language: str = "en"):
        """
        model_size:   tiny.en, base.en, small.en, medium.en, distil-medium.en, large-v3
                      (bigger = more accurate but much slower on CPU)
        device:       "cpu" or "cuda"
        compute_type: "int8" (fastest on CPU), "float16" (GPU)
        beam_size:    1 = greedy decoding (fastest); 5 = slower, slightly more accurate
        """
        self.beam_size = beam_size
        self.language = None if language in (None, "", "auto") else language
        print(f"[transcriber] loading '{model_size}' on {device} ({compute_type})...")
        self.model = WhisperModel(
            model_size,
            device=device,
            compute_type=compute_type,
            cpu_threads=os.cpu_count() or 4,
        )
        self._warm_up()
        print("[transcriber] model ready")

    def _warm_up(self):
        # The first real call is much slower (lazy init); pay that cost now.
        try:
            list(self.model.transcribe(np.zeros(16000, dtype=np.float32), language=self.language)[0])
        except Exception as e:
            print(f"[transcriber] warm-up skipped: {e!r}")

    def transcribe(self, audio: np.ndarray) -> str:
        if audio.size == 0:
            return ""
        t0 = time.perf_counter()
        segments, _info = self.model.transcribe(
            audio,
            language=self.language,
            beam_size=self.beam_size,
            vad_filter=True,
            condition_on_previous_text=False,
            without_timestamps=True,
        )
        text = " ".join(seg.text.strip() for seg in segments).strip()
        secs = audio.size / 16000
        print(f"[transcriber] {secs:.1f}s audio -> {time.perf_counter() - t0:.2f}s")
        return text
