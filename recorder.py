"""Audio recording for push-to-talk transcription.

Keeps a single microphone stream running for the life of the app and
marks which slice of it to extract, rather than opening/closing the
stream on every key press. Opening a fresh stream each time has enough
startup latency to clip the first word or two of what you say right
after pressing the hotkey — this avoids that.
"""
import threading
from collections import deque

import numpy as np
import sounddevice as sd


class AudioRecorder:
    SAMPLE_RATE = 16000

    # Small rolling pre-buffer so speech that starts right as you press
    # the hotkey (fractionally before your brain/finger fully lands on
    # it) isn't clipped either.
    PREROLL_SECONDS = 0.3

    # Hard cap on the rolling buffer so memory doesn't grow unbounded
    # if the stream is left running for a long time.
    MAX_BUFFER_SECONDS = 60

    def __init__(self):
        self._lock = threading.Lock()
        maxlen = int(self.MAX_BUFFER_SECONDS * self.SAMPLE_RATE)
        self._buffer = deque(maxlen=maxlen)
        self._mark = None          # logical sample index where recording started
        self._total_samples = 0
        self._stream = sd.InputStream(
            samplerate=self.SAMPLE_RATE,
            channels=1,
            dtype="float32",
            callback=self._callback,
        )
        self._stream.start()

    def _callback(self, indata, frames, time_info, status):
        if status:
            print(f"[recorder] status: {status}")
        with self._lock:
            self._buffer.extend(indata[:, 0])
            self._total_samples += frames

    def start(self):
        """Mark the point to extract audio from, with a small preroll."""
        with self._lock:
            preroll = int(self.PREROLL_SECONDS * self.SAMPLE_RATE)
            self._mark = max(0, self._total_samples - preroll)

    def stop(self) -> np.ndarray:
        """Return the audio captured since the last start() call."""
        with self._lock:
            if self._mark is None:
                return np.array([], dtype=np.float32)
            buffer_start = self._total_samples - len(self._buffer)
            start_idx = max(0, self._mark - buffer_start)
            audio = np.array(self._buffer, dtype=np.float32)[start_idx:]
            self._mark = None
            return audio

    @property
    def is_recording(self) -> bool:
        return self._mark is not None

    def close(self):
        self._stream.stop()
        self._stream.close()