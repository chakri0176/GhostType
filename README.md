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
Set `"offline_only": true` in the settings file to enforce that.

## Run

```bash
python main.py          # or pythonw main.py on Windows for no console window
```

Wait for the tray icon to turn blue, then hold **Ctrl + Win**, speak, release.
Quit from the tray menu or with Ctrl+C in the terminal.

### Start on login (Windows)

```bash
python install_autostart.py            # install
python install_autostart.py --remove   # uninstall
```

## Ask mode (speak a question, get the answer pasted)

Same hotkey as dictation. Start with the trigger phrase and the rest is answered by an AI model and
**pasted where your cursor is** (Notepad, email, chat, anywhere):

> Hold Ctrl+Win: "Hey Ghost, write a two-line apology for missing the meeting." -> release -> the apology appears.

Anything you say *without* the trigger is dictated as usual.

Setup (settings file: tray menu -> **Open settings file**, then restart):
```json
"ai_provider": "anthropic",      // or "openai"
"ai_api_key": "your key here"    // or set env var ANTHROPIC_API_KEY / OPENAI_API_KEY
```
Other options: `ask_trigger` (default `"hey ghost"`), `ask_mode` (`prefix` | `always` | `off`),
`ai_model` (blank = `claude-haiku-5-5` / `gpt-4o-mini`), `ai_max_tokens`, `ai_timeout_seconds`.
The tray item **Answer everything I say** makes every phrase a question without the trigger.

Notes: only the *text* of your question is sent to the provider, never audio. The key is stored
in plain text in `config.json` - fine for personal testing; move it to a credential store before
distributing. If Whisper mishears the trigger, the phrase is dictated instead; pick a trigger that
is easy to recognise (a distinct two-word phrase works best).

## Configuration

Settings live in a JSON file, created on first run: `%APPDATA%\GhostType\config.json`
(macOS `~/Library/Application Support/GhostType`, Linux `~/.config/GhostType`).
Open it from the tray menu (**Open settings file**), edit, then restart GhostType. Bad values are
ignored with a warning in the log, so a typo can't stop the app starting.

| Setting | Default | Notes |
|---|---|---|
| `model_size` | `small.en` | `tiny.en`/`base.en` faster; `medium.en`/`distil-medium.en`/`large-v3` more accurate, slower |
| `device` / `compute_type` | `cpu` / `int8` | `cuda` / `float16` on an NVIDIA GPU |
| `beam_size` | `1` | 1 = fastest; 5 = slightly more accurate |
| `language` | `en` | `auto` for multilingual models |
| `hotkey` | `["ctrl","win"]` | any of `ctrl`, `alt`, `shift`, `win`, held together |
| `min_recording_seconds` | `0.4` | shorter taps are ignored |
| `clean_transcript` | `true` | also toggleable in the tray |
| `sound_cues` | `true` | |
| `restore_clipboard` | `true` | |
| `offline_only` | `false` | set `true` once the model is downloaded |
| `log_transcripts` | `false` | privacy: keep off so speech is never written to disk |
| `ask_mode` / `ask_trigger` | `prefix` / `hey ghost` | see Ask mode above |
| `ai_provider` / `ai_model` / `ai_api_key` | `anthropic` / blank / blank | AI provider settings for ask mode |

Logs: `%APPDATA%\GhostType\logs\ghosttype.log` (rotating). Tray menu -> **Open log folder**.

Run `python test_hotkey.py` to see exactly how your keyboard reports a key before binding to it —
laptop F-keys are often media keys, and left/right Ctrl can be indistinguishable.

## Packaging for a trial user (Windows)

```
build_windows.bat        # produces dist\GhostType\GhostType.exe (no console window)
```
Zip the `dist\GhostType` folder and send it. The speech model downloads on first launch.
Pushing a `vX.Y.Z` git tag makes GitHub Actions build the same thing as a downloadable artifact.
See [PRODUCTION_READINESS.md](PRODUCTION_READINESS.md) for the full checklist and [PRIVACY.md](PRIVACY.md).

## Platform notes

- **Windows** – works out of the box. If the target app runs as Administrator, run GhostType elevated too.
- **macOS** – grant Microphone, Accessibility and Input Monitoring to your terminal/Python in
  System Settings → Privacy & Security. (The Win key is the Command key on macOS; if that clashes, set `"hotkey": ["ctrl","alt"]`.)
- **Linux** – X11 works directly. On Wayland install `ydotool` and run `ydotoold`; `paste.py` switches to it automatically.

## Project layout

```
main.py         tray app, hotkey handling, orchestration
config.py       user settings (JSON) with validation
logsetup.py     rotating logs, crash capture
single_instance.py  one-copy-at-a-time lock
recorder.py     always-on mic stream with pre-roll buffer
transcriber.py  faster-whisper wrapper
cleanup.py      rule-based transcript tidy-up
askmode.py      spoken-trigger detection for ask mode
ai.py           Anthropic/OpenAI client (stdlib only)
paste.py        clipboard + simulated paste (Windows/macOS/X11/Wayland)
sounds.py       start/stop beeps
install_autostart.py  Windows login startup
tests/          pytest tests (cleanup, config, logging, lock) (pip install -r requirements-dev.txt; pytest)
```

## How it works

```
hold Ctrl+Win → recorder marks start (+0.3 s pre-roll)
release       → audio slice → faster-whisper → cleanup → clipboard → Ctrl/Cmd+V → clipboard restored
```
