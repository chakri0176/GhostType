"""
GhostType: push-to-talk local voice dictation, running as a background tray app.
Hold the hotkey (default Ctrl + Win), speak, release - the transcript is pasted into
whatever app has focus. Speech-to-text runs fully on this machine; nothing is uploaded.

Settings live in config.json (tray menu -> Open settings file). Logs rotate in the
per-user app folder (tray menu -> Open log folder).
"""
import faulthandler
import logging
import os
import signal
import subprocess
import sys
import threading

import config as cfgmod
from logsetup import log_dir, setup_logging

SETTINGS, _CONFIG_WARNINGS = cfgmod.load_config()
log = setup_logging()
for _w in _CONFIG_WARNINGS:
    log.warning("[config] %s", _w)

# Must be set before huggingface/faster-whisper are imported.
if SETTINGS["offline_only"]:
    os.environ.setdefault("HF_HUB_OFFLINE", "1")

from pynput import keyboard  # noqa: E402
import pystray  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

import ai  # noqa: E402
import askmode  # noqa: E402
import single_instance  # noqa: E402
import sounds  # noqa: E402
from cleanup import clean_transcript  # noqa: E402
from paste import paste_text  # noqa: E402
from recorder import AudioRecorder  # noqa: E402
from transcriber import Transcriber  # noqa: E402

APP = cfgmod.APP_NAME

_KEY_VARIANTS = {
    "ctrl": {keyboard.Key.ctrl, keyboard.Key.ctrl_l, keyboard.Key.ctrl_r},
    "alt": {keyboard.Key.alt, keyboard.Key.alt_l, keyboard.Key.alt_r, keyboard.Key.alt_gr},
    "shift": {keyboard.Key.shift, keyboard.Key.shift_l, keyboard.Key.shift_r},
    "win": {keyboard.Key.cmd, keyboard.Key.cmd_l, keyboard.Key.cmd_r},
}
REQUIRED = set(SETTINGS["hotkey"])
COMBO_VARIANTS = {name: _KEY_VARIANTS[name] for name in REQUIRED}

recorder = None
transcriber = None  # loaded in the background so the tray icon appears instantly
listener = None

_held = set()
_active = False
_lock = threading.Lock()
_tray_icon = None
_stop_event = threading.Event()
_clean_enabled = SETTINGS["clean_transcript"]
_ask_mode = SETTINGS["ask_mode"]  # prefix | always | off (tray can switch to/from always)


# ---------------------------------------------------------------- helpers
def _make_dot(color):
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    ImageDraw.Draw(img).ellipse((8, 8, 56, 56), fill=color)
    return img


_IMG_LOADING = _make_dot((200, 180, 60, 255))   # amber: model loading / transcribing
_IMG_IDLE = _make_dot((70, 130, 180, 255))      # blue: ready
_IMG_RECORDING = _make_dot((220, 50, 50, 255))  # red: recording
_IMG_ERROR = _make_dot((120, 120, 120, 255))    # grey: failed to start


def _set_tray(image, title):
    if _tray_icon is not None:
        _tray_icon.icon = image
        _tray_icon.title = title


def _notify(message):
    try:
        if _tray_icon is not None:
            _tray_icon.notify(message, APP)
    except Exception:
        pass  # not every tray backend supports notifications


def _fatal(message):
    """Report a startup failure visibly even when there is no console."""
    log.error(message)
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.user32.MessageBoxW(0, message, APP, 0x10)
        except Exception:
            pass


def _open_path(path):
    try:
        if sys.platform == "win32":
            os.startfile(str(path))  # noqa: S606
        elif sys.platform == "darwin":
            subprocess.Popen(["open", str(path)])
        else:
            subprocess.Popen(["xdg-open", str(path)])
    except Exception as e:
        log.error("could not open %s: %r", path, e)


def _cue(fn):
    if SETTINGS["sound_cues"]:
        fn()


def _canonical(key):
    for name, variants in COMBO_VARIANTS.items():
        if key in variants:
            return name
    return None


# ------------------------------------------------------------ core logic
def _answer_and_paste(question):
    """Ask mode: send the spoken question to the AI and paste its answer."""
    log.info("[main] ask: %s", question if SETTINGS["log_transcripts"] else f"({len(question)} chars)")
    _set_tray(_IMG_LOADING, f"{APP} (thinking...)")
    try:
        reply = ai.answer(question, SETTINGS)
    except ai.AIError as e:
        log.warning("[main] ask failed: %s", e)
        _notify(str(e))
        _cue(sounds.error_cue)
        return
    log.info("[main] answer ready (%d chars)", len(reply))
    paste_text(reply, restore_clipboard=SETTINGS["restore_clipboard"])


def _handle_release():
    try:
        audio = recorder.stop()
        _cue(sounds.stop_cue)
        if audio.size < SETTINGS["min_recording_seconds"] * recorder.SAMPLE_RATE:
            log.info("[main] (too short, ignored)")
            return
        _set_tray(_IMG_LOADING, f"{APP} (transcribing...)")
        text = transcriber.transcribe(audio) if transcriber else ""

        if _ask_mode != "off":
            question = askmode.extract_question(text, SETTINGS["ask_trigger"], always=(_ask_mode == "always"))
            if question is not None:
                if question:
                    _answer_and_paste(question)
                else:
                    log.info("[main] (trigger heard with no question, ignored)")
                return

        if _clean_enabled:
            text = clean_transcript(text)
        if text:
            # Transcripts are private: only written to the log if explicitly enabled.
            log.info("[main] > %s", text if SETTINGS["log_transcripts"] else f"({len(text)} chars pasted)")
            paste_text(text, restore_clipboard=SETTINGS["restore_clipboard"])
        else:
            log.info("[main] (no speech detected)")
    except Exception:
        log.exception("[main] transcription/paste failed")
        _cue(sounds.error_cue)
    finally:
        _set_tray(_IMG_IDLE, f"{APP} (idle)")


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
                recorder.start()
                _cue(sounds.start_cue)
                _set_tray(_IMG_RECORDING, f"{APP} (recording...)")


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
    try:
        log.info("[main] loading model '%s'...", SETTINGS["model_size"])
        if not SETTINGS["offline_only"]:
            _notify("Loading speech model. The first run downloads it and needs internet once.")
        transcriber = Transcriber(
            model_size=SETTINGS["model_size"],
            device=SETTINGS["device"],
            compute_type=SETTINGS["compute_type"],
            beam_size=SETTINGS["beam_size"],
            language=SETTINGS["language"],
        )
    except Exception:
        log.exception("[main] model failed to load")
        _set_tray(_IMG_ERROR, f"{APP} (model failed to load - see log)")
        _notify("Could not load the speech model. Check your internet connection (first run) "
                "or the model settings, then restart. Details are in the log.")
        return
    log.info("[main] model ready")
    _set_tray(_IMG_IDLE, f"{APP} (idle)")
    listener = keyboard.Listener(on_press=on_press, on_release=on_release)
    listener.start()


# --------------------------------------------------------------- shutdown
def _force_exit(stuck=False):
    """Hard-exit; if something was stuck, first record where every thread was."""
    if stuck:
        try:
            with open(log_dir() / "shutdown-trace.txt", "w") as f:
                faulthandler.dump_traceback(file=f, all_threads=True)
        except Exception:
            pass
    logging.shutdown()
    os._exit(0)


def _cleanup():
    for step in (
        lambda: listener.stop() if listener is not None else None,
        lambda: recorder.close() if recorder is not None else None,
        lambda: _tray_icon.stop() if _tray_icon is not None else None,
        single_instance.release,
    ):
        try:
            step()
        except Exception:
            log.exception("[main] cleanup step failed")


def _shutdown(*_args):
    """Stop everything and exit the process. Never blocks for more than ~3 s."""
    if _stop_event.is_set():
        return
    _stop_event.set()
    log.info("[main] quitting")
    # Watchdog first: even if cleanup or this function hangs, the process still exits.
    watchdog = threading.Timer(3.0, _force_exit, kwargs={"stuck": True})
    watchdog.daemon = True
    watchdog.start()
    worker = threading.Thread(target=_cleanup, daemon=True)
    worker.start()
    worker.join(2.0)  # a stuck audio/tray call must not keep us alive
    _force_exit(stuck=worker.is_alive())


_ctrl_handler_ref = None  # keep the ctypes callback alive


def _install_interrupt_handlers():
    """Make Ctrl+C / Ctrl+Break / closing the console always quit the app."""
    try:
        signal.signal(signal.SIGINT, _shutdown)
        if hasattr(signal, "SIGBREAK"):
            signal.signal(signal.SIGBREAK, _shutdown)
    except (ValueError, OSError):
        pass  # not on the main thread

    if sys.platform == "win32" and sys.__stdout__ is not None:
        # Windows delivers console events on a separate OS thread, so this works even
        # if the main thread is blocked inside a native audio/GUI call.
        try:
            import ctypes
            global _ctrl_handler_ref
            handler_type = ctypes.WINFUNCTYPE(ctypes.c_int, ctypes.c_uint)

            def _on_console_event(event):
                if event in (0, 1, 2, 5, 6):  # CTRL_C, CTRL_BREAK, CLOSE, LOGOFF, SHUTDOWN
                    threading.Thread(target=_shutdown, daemon=True).start()
                    return 1
                return 0

            _ctrl_handler_ref = handler_type(_on_console_event)
            ctypes.windll.kernel32.SetConsoleCtrlHandler(_ctrl_handler_ref, 1)
        except Exception:
            log.exception("[main] could not install console handler")


# ------------------------------------------------------------------- tray
def _toggle_cleanup(icon, item):
    global _clean_enabled
    _clean_enabled = not _clean_enabled


def _toggle_ask_always(icon, item):
    global _ask_mode
    if _ask_mode == "always":
        _ask_mode = SETTINGS["ask_mode"] if SETTINGS["ask_mode"] != "always" else "prefix"
    else:
        _ask_mode = "always"


def _build_menu():
    return pystray.Menu(
        pystray.MenuItem(f"{APP} v{cfgmod.__version__}", None, enabled=False),
        pystray.MenuItem("Clean up filler words", _toggle_cleanup, checked=lambda item: _clean_enabled),
        pystray.MenuItem("Answer everything I say (ask mode)", _toggle_ask_always,
                         checked=lambda item: _ask_mode == "always"),
        pystray.MenuItem("Open settings file", lambda icon, item: _open_path(cfgmod.config_path())),
        pystray.MenuItem("Open log folder", lambda icon, item: _open_path(log_dir())),
        pystray.MenuItem("Quit", lambda icon, item: _shutdown()),
    )


def main():
    global _tray_icon, recorder

    _install_interrupt_handlers()

    if not single_instance.acquire():
        _fatal(f"{APP} is already running - look for its icon in the system tray.")
        return

    try:
        recorder = AudioRecorder()
    except Exception as e:
        log.exception("[main] microphone init failed")
        _fatal(f"{APP} could not open a microphone ({e}).\n\nCheck that a microphone is connected, "
               "enabled, and that this app is allowed to use it (Windows: Settings > Privacy > Microphone).")
        single_instance.release()
        return

    log.info("[main] %s v%s starting; hotkey=%s", APP, cfgmod.__version__, "+".join(sorted(REQUIRED)))
    _tray_icon = pystray.Icon("ghosttype", _IMG_LOADING, f"{APP} (loading model...)", menu=_build_menu())
    threading.Thread(target=_load_model_then_listen, daemon=True).start()

    if sys.platform == "darwin":
        # macOS requires the tray loop on the main thread.
        _tray_icon.run()
        _shutdown()
        return

    # Windows/Linux: tray runs in the background; the main thread just idles in short
    # slices (the interrupt handlers above do the actual quitting).
    _tray_icon.run_detached()
    while not _stop_event.is_set():
        _stop_event.wait(0.2)


if __name__ == "__main__":
    main()
