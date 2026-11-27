# Wispr-lite

Push-to-talk, fully offline voice dictation. Hold a hotkey, speak, release —
your words get transcribed locally (faster-whisper) and pasted into whatever
app currently has focus.

## 1. Install

```bash
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

The first time you run it, faster-whisper will download the model weights
(a few hundred MB for "small") — that step needs internet once, then it's
fully offline.

## 2. Run

```bash
python3 main.py
```

Hold **F9**, speak, release — the transcript gets pasted wherever your
cursor/focus is. Ctrl+C in the terminal to quit.

Change the hotkey, model size, or device (cpu/cuda) at the top of `main.py`.

## 3. OS-specific setup

### macOS
- On first run, macOS will need you to grant:
  - **Microphone** access
  - **Accessibility** access (for the paste keystroke)
  - **Input Monitoring** access (for the global hotkey to work outside the
    terminal app)
- Grant these to your terminal app (or the built binary if you package it)
  in System Settings → Privacy & Security.

### Windows
- Works out of the box. If the app you're pasting into is running as
  Administrator, run this script as Administrator too (Windows blocks
  simulated input from a lower-privilege process into an elevated one).

### Linux
- **X11**: works out of the box.
- **Wayland**: X11 input-simulation tools don't work here by design. Install
  `ydotool` and make sure the `ydotoold` daemon is running — `paste.py`
  automatically switches to it when it detects a Wayland session. If
  `ydotool` isn't installed, you'll see a clear message telling you to
  install it (or switch to an X11 session).

## 4. Tuning

- **Model size** (`main.py` → `MODEL_SIZE`): `tiny`/`base` = fastest, less
  accurate. `small` = good default. `medium`/`large-v3` = most accurate,
  needs more compute — GPU (`DEVICE="cuda"`) recommended above `small`.
- **Hotkey**: any `pynput.keyboard.Key` value. Default is `keyboard.Key.ctrl_r`
  (right Ctrl). **Beware F1-F12 on laptops** — they're often hardware
  media/system keys that never reach pynput as `Key.f9` etc. Run
  `test_hotkey.py` and press your intended key to see what it actually
  reports before binding to it.
- **Language**: `transcriber.py` defaults to English (`language="en"`) for
  speed/accuracy; set to `None` for auto-detection.

## 5. Natural next steps (not included yet)

- **Tray icon** instead of a terminal window (`pystray` + `Pillow`) so it
  runs quietly in the background with a recording-state indicator.
- **LLM cleanup pass** on the raw transcript (strip filler words, fix
  punctuation/formatting) before pasting — this is a big part of why tools
  like Wispr Flow feel polished. Can be a local small model or an API call.
- **Auto-start on login** (LaunchAgent on macOS, Task Scheduler on Windows,
  systemd user service on Linux).
- **Sound cue** on record start/stop so you don't have to watch the terminal.

## How it works

```
hold F9 → AudioRecorder captures mic (16kHz mono)
release F9 → faster-whisper transcribes the buffered audio
           → result copied to clipboard
           → simulated Cmd/Ctrl+V pastes it into the focused app
           → original clipboard contents restored
```
