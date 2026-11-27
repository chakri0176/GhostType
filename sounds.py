"""Tiny audio cues for record start/stop. Silent no-op where unsupported."""
import platform
import threading

try:
    import winsound  # Windows only
except ImportError:  # pragma: no cover
    winsound = None


def _beep(freq: int, ms: int):
    if winsound is None:
        return
    try:
        winsound.Beep(freq, ms)
    except Exception:
        pass


def _async(freq: int, ms: int):
    # Beep blocks; run off the hotkey thread so it never delays recording.
    threading.Thread(target=_beep, args=(freq, ms), daemon=True).start()


def start_cue():
    _async(880, 70)


def stop_cue():
    _async(600, 70)


def error_cue():
    _async(300, 200)
