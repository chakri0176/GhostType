"""
Wispr-lite: push-to-talk local voice dictation, running as a background
tray app. Hold the hotkey combo, speak, release either key — the
transcript is pasted into whatever app currently has focus. Runs fully
offline once models are cached.
"""
import os
import sys
import threading

# Force fully offline mode: skip any network calls to Hugging Face Hub
# and only use whatever model files are already cached locally. Flip
# this on once you've downloaded the model size(s) you want.
OFFLINE_ONLY = False
if OFFLINE_ONLY:
    os.environ.setdefault("HF_HUB_OFFLINE", "1")

from pynput import keyboard  # noqa: E402
import pystray  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

from recorder import AudioRecorder  # noqa: E402
from transcriber import Transcriber  # noqa: E402
from paste import paste_text  # noqa: E402

# ------------- logging (there's no console when run via pythonw.exe) -----
# print() would error or silently vanish with no console attached, so
# route stdout/stderr to a log file instead. Check this file if
# something seems wrong and you can't see a terminal.
LOG_PATH = os.path.join(os.path.expanduser("~"), "wispr-lite.log")
if sys.stdout is None or not hasattr(sys.stdout, "write"):
    _log_file = open(LOG_PATH, "a", buffering=1, encoding="utf-8")
    sys.stdout = _log_file
    sys.stderr = _log_file
# ---------------------------------------------------------------------------

# ---------------- config ----------------
MODEL_SIZE = "distil-medium.en"
DEVICE = "cpu"
COMPUTE_TYPE = "int8"

# Hold Ctrl + Windows together to record, release either to stop.
COMBO_VARIANTS = {
    "ctrl": {keyboard.Key.ctrl, keyboard.Key.ctrl_l, keyboard.Key.ctrl_r},
    "win": {keyboard.Key.cmd, keyboard.Key.cmd_l, keyboard.Key.cmd_r},
}
REQUIRED = set(COMBO_VARIANTS.keys())
# -----------------------------------------

recorder = AudioRecorder()
transcriber = None  # loaded in the background so the tray icon appears instantly
listener = None

_held = set()
_active = False
_lock = threading.Lock()
_tray_icon = None


def _make_dot(color):
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    ImageDraw.Draw(img).ellipse((8, 8, 56, 56), fill=color)
    return img


_IMG_LOADING = _make_dot((200, 180, 60, 255))   # amber: model still loading
_IMG_IDLE = _make_dot((70, 130, 180, 255))      # blue: ready, not recording
_IMG_RECORDING = _make_dot((220, 50, 50, 255))  # red: recording


def _set_tray(image, title):
    if _tray_icon is not None:
        _tray_icon.icon = image
        _tray_icon.title = title


def _canonical(key):
    for name, variants in COMBO_VARIANTS.items():
        if key in variants:
            return name
    return None


def _handle_release():
    audio = recorder.stop()
    print("[main] transcribing...")
    text = transcriber.transcribe(audio) if transcriber else ""
    if text:
        print(f"[main] > {text}")
        paste_text(text)
    else:
        print("[main] (no speech detected)")
    _set_tray(_IMG_IDLE, "Wispr-lite (idle)")


def on_press(key):
    global _active
    if transcriber is None:
        return  # still loading the model, ignore hotkey for now
    name = _canonical(key)
    if name:
        with _lock:
            _held.add(name)
            if _held >= REQUIRED and not _active:
                _active = True
                print("[main] recording...")
                recorder.start()
                _set_tray(_IMG_RECORDING, "Wispr-lite (recording...)")


def on_release(key):
    global _active
    name = _canonical(key)
    if name:
        with _lock:
            _held.discard(name)
            if _active and not (_held >= REQUIRED):
                _active = False
                threading.Thread(target=_handle_release, daemon=True).start()


def _load_model_then_listen():
    global transcriber, listener
    print(f"[main] loading model '{MODEL_SIZE}'...")
    transcriber = Transcriber(model_size=MODEL_SIZE, device=DEVICE, compute_type=COMPUTE_TYPE)
    print("[main] model ready")
    _set_tray(_IMG_IDLE, "Wispr-lite (idle)")

    listener = keyboard.Listener(on_press=on_press, on_release=on_release)
    listener.start()


def _quit(icon, item):
    print("[main] quitting")
    if listener is not None:
        listener.stop()
    recorder.close()
    icon.stop()


def main():
    global _tray_icon
    _tray_icon = pystray.Icon(
        "wispr-lite",
        _IMG_LOADING,
        "Wispr-lite (loading model...)",
        menu=pystray.Menu(pystray.MenuItem("Quit", _quit)),
    )
    threading.Thread(target=_load_model_then_listen, daemon=True).start()
    _tray_icon.run()  # blocks here until Quit is clicked; hold Ctrl+Win anytime to dictate


if __name__ == "__main__":
    main()