import io
import json
import os
import sys
import urllib.error

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import ai  # noqa: E402
import config  # noqa: E402


class _Resp(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def _settings(**kw):
    s = {k: (list(v) if isinstance(v, list) else v) for k, v in config.DEFAULTS.items()}
    s.update(kw)
    return s


def _patch(monkeypatch, payload=None, error=None):
    seen = {}

    def fake_urlopen(req, timeout=None):
        seen["url"] = req.full_url
        seen["headers"] = {k.lower(): v for k, v in req.header_items()}
        seen["body"] = json.loads(req.data.decode())
        seen["timeout"] = timeout
        if error:
            raise error
        return _Resp(json.dumps(payload).encode())

    monkeypatch.setattr(ai.urllib.request, "urlopen", fake_urlopen)
    return seen


def test_anthropic_request_and_parse(monkeypatch):
    seen = _patch(monkeypatch, {"content": [{"type": "text", "text": " 42 "}]})
    out = ai.answer("meaning of life?", _settings(ai_provider="anthropic", ai_api_key="sk-test"))
    assert out == "42"
    assert seen["url"] == "https://api.anthropic.com/v1/messages"
    assert seen["headers"]["x-api-key"] == "sk-test"
    assert seen["body"]["model"] == ai.DEFAULT_MODELS["anthropic"]
    assert seen["body"]["messages"] == [{"role": "user", "content": "meaning of life?"}]
    assert seen["body"]["system"] == ai.SYSTEM_PROMPT


def test_openai_request_and_parse(monkeypatch):
    seen = _patch(monkeypatch, {"choices": [{"message": {"content": "hello"}}]})
    out = ai.answer("hi", _settings(ai_provider="openai", ai_api_key="sk-o", ai_model="gpt-x"))
    assert out == "hello"
    assert seen["url"].endswith("/chat/completions")
    assert seen["headers"]["authorization"] == "Bearer sk-o"
    assert seen["body"]["model"] == "gpt-x"
    assert seen["body"]["messages"][0]["role"] == "system"


def test_missing_key_raises_without_network(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("GHOSTTYPE_API_KEY", raising=False)
    seen = _patch(monkeypatch, {})
    with pytest.raises(ai.AIError, match="No AI API key"):
        ai.answer("x", _settings())
    assert "url" not in seen


def test_key_from_environment(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "env-key")
    seen = _patch(monkeypatch, {"content": [{"type": "text", "text": "ok"}]})
    assert ai.answer("x", _settings()) == "ok"
    assert seen["headers"]["x-api-key"] == "env-key"


@pytest.mark.parametrize("code,fragment", [(401, "rejected the API key"), (429, "rate limit"), (500, "HTTP 500")])
def test_http_errors_are_friendly_and_never_leak_key(monkeypatch, code, fragment):
    err = urllib.error.HTTPError("u", code, "m", {}, io.BytesIO(b"secret-body sk-leak"))
    _patch(monkeypatch, error=err)
    with pytest.raises(ai.AIError) as e:
        ai.answer("x", _settings(ai_api_key="sk-leak"))
    assert fragment in str(e.value) and "sk-leak" not in str(e.value)


def test_network_down(monkeypatch):
    _patch(monkeypatch, error=urllib.error.URLError("dns"))
    with pytest.raises(ai.AIError, match="internet"):
        ai.answer("x", _settings(ai_api_key="k"))


def test_empty_answer_rejected(monkeypatch):
    _patch(monkeypatch, {"content": []})
    with pytest.raises(ai.AIError, match="empty"):
        ai.answer("x", _settings(ai_api_key="k"))
