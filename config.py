"""User-editable settings for GhostType, stored as JSON in the per-user app folder.

Windows: %APPDATA%/GhostType/config.json   macOS: ~/Library/Application Support/GhostType
Linux:   ~/.config/GhostType/config.json

Missing keys fall back to defaults; wrong-typed or unknown values are ignored
(with a warning) so a typo in the file can never stop the app from starting.
Standard library only, so it is safe to import anywhere.
"""
import json
import os
import sys
from pathlib import Path

APP_NAME = "GhostType"
__version__ = "1.0.0"

VALID_HOTKEY_KEYS = ("ctrl", "alt", "shift", "win")
_CHOICES = {"ask_mode": ("prefix", "always", "off"), "ai_provider": ("anthropic", "openai")}
_ALLOW_EMPTY = ("ai_model", "ai_api_key")

DEFAULTS = {
    "model_size": "small.en",        # tiny.en | base.en | small.en | medium.en | distil-medium.en | large-v3
    "device": "cpu",                 # cpu | cuda
    "compute_type": "int8",          # int8 (cpu) | float16 (cuda)
    "beam_size": 1,                  # 1 = fastest, 5 = slightly more accurate
    "language": "en",                # "auto" for multilingual models
    "hotkey": ["ctrl", "win"],       # any of: ctrl, alt, shift, win (hold together)
    "min_recording_seconds": 0.4,    # ignore accidental taps shorter than this
    "clean_transcript": True,        # remove fillers, fix caps/spacing
    "sound_cues": True,              # beep on record start/stop
    "restore_clipboard": True,       # put your previous clipboard text back after pasting
    "offline_only": False,           # True once the model is downloaded: never touch the network
    "log_transcripts": False,        # PRIVACY: keep False so what you say is never written to disk

    # --- Ask mode: speak "<trigger> <question>" and the AI's answer is pasted instead ---
    "ask_mode": "prefix",            # prefix = only after the trigger phrase | always = answer everything | off
    "ask_trigger": "hey ghost",
    "ai_provider": "anthropic",      # anthropic | openai
    "ai_model": "",                  # blank = provider default (claude-haiku-5-5 / gpt-4o-mini)
    "ai_api_key": "",                # or set env var ANTHROPIC_API_KEY / OPENAI_API_KEY / GHOSTTYPE_API_KEY
    "ai_max_tokens": 600,
    "ai_timeout_seconds": 30,
}


def app_dir() -> Path:
    """Per-user folder for config and logs (created if needed)."""
    if sys.platform == "win32":
        base = Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming")
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    d = base / APP_NAME
    d.mkdir(parents=True, exist_ok=True)
    return d


def config_path() -> Path:
    return app_dir() / "config.json"


def _valid(key, value) -> bool:
    default = DEFAULTS[key]
    if key == "hotkey":
        return (isinstance(value, list) and len(value) >= 1
                and all(isinstance(v, str) and v.lower() in VALID_HOTKEY_KEYS for v in value))
    if key in _CHOICES:
        return isinstance(value, str) and value.lower() in _CHOICES[key]
    if isinstance(default, bool):
        return isinstance(value, bool)
    if isinstance(default, int):
        return isinstance(value, int) and not isinstance(value, bool) and value >= 1
    if isinstance(default, float):
        return isinstance(value, (int, float)) and not isinstance(value, bool) and value >= 0
    if isinstance(default, str):
        return isinstance(value, str) and (key in _ALLOW_EMPTY or value.strip() != "")
    return False


def load_config(path=None):
    """Return (settings, warnings). Writes a default file on first run."""
    path = Path(path) if path else config_path()
    warnings = []
    cfg = {k: (list(v) if isinstance(v, list) else v) for k, v in DEFAULTS.items()}

    if not path.exists():
        try:
            path.write_text(json.dumps(DEFAULTS, indent=2) + "\n", encoding="utf-8")
        except OSError as e:
            warnings.append(f"could not write default config: {e}")
        return cfg, warnings

    try:
        user = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(user, dict):
            raise ValueError("top level must be a JSON object")
    except (OSError, ValueError) as e:  # JSONDecodeError is a ValueError
        warnings.append(f"config unreadable ({e}); using defaults")
        return cfg, warnings

    for key, value in user.items():
        if key not in DEFAULTS:
            warnings.append(f"unknown setting '{key}' ignored")
        elif _valid(key, value):
            if key == "hotkey":
                cfg[key] = [v.lower() for v in value]
            elif key in _CHOICES:
                cfg[key] = value.lower()
            else:
                cfg[key] = value
        else:
            warnings.append(f"invalid value for '{key}' ignored (using {DEFAULTS[key]!r})")
    return cfg, warnings
