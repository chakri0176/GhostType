"""Light, rule-based cleanup of raw Whisper transcripts before pasting.

Deliberately conservative: it only removes unambiguous verbal fillers,
collapses stutter-style repeats, and fixes spacing/capitalisation. It never
rewrites wording, so what you said is what gets pasted.
"""
import re

# Standalone filler sounds (never real words in English dictation).
_FILLER_SOUNDS = r"(?:u+m+|u+h+|e+r+m*|a+h+m+|h+m+|m+h*m+)"
_FILLER_RE = re.compile(rf"\b{_FILLER_SOUNDS}\b[,.]?\s*", re.IGNORECASE)

# "you know," / "I mean," only when used as a comma-delimited aside.
_ASIDE_RE = re.compile(r"(?:(?<=,)|^)\s*(?:you know|i mean)\s*,\s*", re.IGNORECASE)

# Immediate word repeats: "the the", "I I" -> "the", "I".
_REPEAT_RE = re.compile(r"\b(\w+)(\s+\1\b)+", re.IGNORECASE)

_SPACE_BEFORE_PUNCT = re.compile(r"\s+([,.!?;:])")
_MULTI_SPACE = re.compile(r"\s{2,}")


def _capitalize_sentences(text: str) -> str:
    out, cap_next = [], True
    for ch in text:
        if cap_next and ch.isalpha():
            out.append(ch.upper())
            cap_next = False
        else:
            out.append(ch)
            if ch in ".!?":
                cap_next = True
    return "".join(out)


def clean_transcript(text: str, remove_fillers: bool = True) -> str:
    """Return a tidied version of `text` ('' stays '')."""
    if not text or not text.strip():
        return ""
    t = text.strip()
    if remove_fillers:
        t = _FILLER_RE.sub(" ", t)
        t = _ASIDE_RE.sub(" ", t)
        t = _REPEAT_RE.sub(r"\1", t)
    t = _SPACE_BEFORE_PUNCT.sub(r"\1", t)
    t = _MULTI_SPACE.sub(" ", t).strip(" ,")
    if not t:
        return ""
    return _capitalize_sentences(t)
