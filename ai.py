"""Minimal client for the AI answer feature (Anthropic or OpenAI). Standard library only.

Only the spoken question text is sent - never audio. The API key is read from config or
an environment variable and is never logged or included in error messages.
"""
import json
import os
import urllib.error
import urllib.request

SYSTEM_PROMPT = (
    "You answer questions that the user spoke aloud. Your reply is pasted directly into "
    "whatever app they are typing in, so reply with plain text only: no markdown, no "
    "headings, no preamble like 'Sure' or 'Here is'. Be concise and accurate. If asked to "
    "write something (an email, a reply, code), output just that text."
)

DEFAULT_MODELS = {"anthropic": "claude-haiku-5-5", "openai": "gpt-4o-mini"}
_ENV_KEYS = {"anthropic": "ANTHROPIC_API_KEY", "openai": "OPENAI_API_KEY"}


class AIError(Exception):
    """User-presentable failure (safe to show in a notification)."""


def resolve_key(settings) -> str:
    provider = settings["ai_provider"]
    return (settings.get("ai_api_key") or os.environ.get("GHOSTTYPE_API_KEY")
            or os.environ.get(_ENV_KEYS.get(provider, ""), "") or "").strip()


def _request(url, headers, body, timeout):
    req = urllib.request.Request(url, data=json.dumps(body).encode("utf-8"),
                                 headers={"Content-Type": "application/json", **headers},
                                 method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        if e.code in (401, 403):
            raise AIError("The AI provider rejected the API key. Check ai_api_key in settings.") from None
        if e.code == 429:
            raise AIError("AI provider rate limit or quota reached. Try again shortly.") from None
        raise AIError(f"AI provider returned an error (HTTP {e.code}).") from None
    except urllib.error.URLError:
        raise AIError("Could not reach the AI provider. Check your internet connection.") from None
    except TimeoutError:
        raise AIError("The AI provider took too long to answer.") from None
    except (ValueError, OSError):
        raise AIError("Unexpected response from the AI provider.") from None


def answer(question: str, settings) -> str:
    """Return the model's answer text for `question`."""
    provider = settings["ai_provider"]
    key = resolve_key(settings)
    if not key:
        raise AIError("No AI API key set. Add ai_api_key to the settings file (tray menu > Open settings file).")
    model = settings.get("ai_model") or DEFAULT_MODELS[provider]
    timeout = settings["ai_timeout_seconds"]
    max_tokens = settings["ai_max_tokens"]

    if provider == "anthropic":
        data = _request(
            "https://api.anthropic.com/v1/messages",
            {"x-api-key": key, "anthropic-version": "2023-06-01"},
            {"model": model, "max_tokens": max_tokens, "system": SYSTEM_PROMPT,
             "messages": [{"role": "user", "content": question}]},
            timeout,
        )
        text = "".join(b.get("text", "") for b in data.get("content", []) if b.get("type") == "text")
    else:
        data = _request(
            "https://api.openai.com/v1/chat/completions",
            {"Authorization": f"Bearer {key}"},
            {"model": model, "max_tokens": max_tokens,
             "messages": [{"role": "system", "content": SYSTEM_PROMPT},
                          {"role": "user", "content": question}]},
            timeout,
        )
        try:
            text = data["choices"][0]["message"]["content"] or ""
        except (KeyError, IndexError, TypeError):
            text = ""

    text = text.strip()
    if not text:
        raise AIError("The AI provider returned an empty answer.")
    return text
