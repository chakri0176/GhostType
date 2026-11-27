# GhostType

Push-to-talk, fully offline voice dictation for the system tray. Hold
**Ctrl + Win**, speak, release — your words are transcribed locally with
[faster-whisper](https://github.com/SYSTRAN/faster-whisper) and pasted into whatever app has focus.

## Features

- **Local & private** – speech-to-text runs on your machine; no audio leaves it.
- **Tray app** – amber = loading model, blue = idle, red = recording/transcribing.
- **No clipped first word** – one always-on mic stream with a 0.3 s pre-roll.
- **Transcript cleanup** – removes "um/uh", stutter repeats, fixes caps/spacing (toggle from the tray menu).
- **Sound cues** on record start/stop (Windows).
- **Clipboard-safe paste** – your previous clipboard contents are restored.
- **Autostart on login** (Windows) via `install_autostart.py`.

## Install

```bash
python -m venv venv
venv\Scripts\activate            # macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
```

The first run downloads the model weights once (needs internet); after that it works offline.
Set `OFFLINE_ONLY = True` in `main.py` to enforce that.

## Run

```bash
python main.py          # or pythonw main.py on Windows for no console window
```

Wait for the tray icon to turn blue, then hold **Ctrl + Win**, speak, release.
Logs go to `~/ghosttype.log` when there is no console. Quit from the tray menu.

### Start on login (Windows)

```bash
python install_autostart.py            # install
python install_autostart.py --remove   # uninstall
```

## Configuration (top of `main.py`)

| Setting | Default | Notes |
|---|---|---|
| `MODEL_SIZE` | `distil-medium.en` | `tiny`/`base`/`small`/`medium`/`large-v3`, or a distil model |
| `DEVICE` / `COMPUTE_TYPE` | `cpu` / `int8` | use `cuda` / `float16` on an NVIDIA GPU |
| `COMBO_VARIANTS` / `REQUIRED` | Ctrl + Win | any `pynput` keys |
| `MIN_RECORDING_SECONDS` | `0.4` | shorter taps are ignored |
| `CLEAN_TRANSCRIPT` | `True` | also toggleable in the tray |
| `SOUND_CUES` | `True` | |

Run `python test_hotkey.py` to see exactly how your keyboard reports a key before binding to it —
laptop F-keys are often media keys, and left/right Ctrl can be indistinguishable.

## Platform notes

- **Windows** – works out of the box. If the target app runs as Administrator, run GhostType elevated too.
- **macOS** – grant Microphone, Accessibility and Input Monitoring to your terminal/Python in
  System Settings → Privacy & Security. (Replace the Win key in `COMBO_VARIANTS` with `Key.cmd`/`Key.alt`.)
- **Linux** – X11 works directly. On Wayland install `ydotool` and run `ydotoold`; `paste.py` switches to it automatically.

## Project layout

```
main.py         tray app, hotkey handling, orchestration
recorder.py     always-on mic stream with pre-roll buffer
transcriber.py  faster-whisper wrapper
cleanup.py      rule-based transcript tidy-up
paste.py        clipboard + simulated paste (Windows/macOS/X11/Wayland)
sounds.py       start/stop beeps
install_autostart.py  Windows login startup
tests/          pytest tests for cleanup (pip install -r requirements-dev.txt; pytest)
```

## How it works

```
hold Ctrl+Win → recorder marks start (+0.3 s pre-roll)
release       → audio slice → faster-whisper → cleanup → clipboard → Ctrl/Cmd+V → clipboard restored
```
