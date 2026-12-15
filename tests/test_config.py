import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import config  # noqa: E402


def test_first_run_writes_defaults(tmp_path):
    p = tmp_path / "config.json"
    cfg, warns = config.load_config(p)
    assert cfg == config.DEFAULTS and warns == []
    assert json.loads(p.read_text()) == config.DEFAULTS


def test_user_values_override_and_rest_default(tmp_path):
    p = tmp_path / "c.json"
    p.write_text(json.dumps({"model_size": "base.en", "sound_cues": False}))
    cfg, warns = config.load_config(p)
    assert cfg["model_size"] == "base.en" and cfg["sound_cues"] is False
    assert cfg["beam_size"] == config.DEFAULTS["beam_size"] and warns == []


def test_bad_json_falls_back(tmp_path):
    p = tmp_path / "c.json"
    p.write_text("{ not json")
    cfg, warns = config.load_config(p)
    assert cfg == config.DEFAULTS and warns


def test_wrong_types_and_unknown_keys_ignored(tmp_path):
    p = tmp_path / "c.json"
    p.write_text(json.dumps({"beam_size": "five", "sound_cues": "yes", "bogus": 1,
                             "min_recording_seconds": -1, "model_size": ""}))
    cfg, warns = config.load_config(p)
    assert cfg == config.DEFAULTS and len(warns) == 5


def test_hotkey_validation_and_normalising(tmp_path):
    p = tmp_path / "c.json"
    p.write_text(json.dumps({"hotkey": ["Ctrl", "ALT"]}))
    assert config.load_config(p)[0]["hotkey"] == ["ctrl", "alt"]
    p.write_text(json.dumps({"hotkey": ["ctrl", "banana"]}))
    cfg, warns = config.load_config(p)
    assert cfg["hotkey"] == ["ctrl", "win"] and warns
    p.write_text(json.dumps({"hotkey": []}))
    assert config.load_config(p)[0]["hotkey"] == ["ctrl", "win"]


def test_transcripts_not_logged_by_default():
    assert config.DEFAULTS["log_transcripts"] is False


def test_defaults_not_mutated(tmp_path):
    p = tmp_path / "c.json"
    cfg, _ = config.load_config(p)
    cfg["hotkey"].append("alt")
    assert config.DEFAULTS["hotkey"] == ["ctrl", "win"]


def test_ask_mode_defaults_and_validation(tmp_path):
    cfg, _ = config.load_config(tmp_path / "a.json")
    assert cfg["ask_mode"] == "prefix" and cfg["ai_api_key"] == "" and cfg["ai_model"] == ""
    p = tmp_path / "b.json"
    p.write_text(json.dumps({"ask_mode": "ALWAYS", "ai_provider": "OpenAI", "ai_api_key": "sk-1", "ai_model": ""}))
    cfg, warns = config.load_config(p)
    assert cfg["ask_mode"] == "always" and cfg["ai_provider"] == "openai" and cfg["ai_api_key"] == "sk-1" and warns == []
    p.write_text(json.dumps({"ask_mode": "sometimes", "ai_provider": "gemini"}))
    cfg, warns = config.load_config(p)
    assert cfg["ask_mode"] == "prefix" and cfg["ai_provider"] == "anthropic" and len(warns) == 2
