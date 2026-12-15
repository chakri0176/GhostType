"""Decide whether a spoken phrase is a question for the AI or text to dictate.

Say the trigger phrase first ("Hey Ghost, what is a mutex?") and the rest is treated as a
question. Whisper may punctuate the trigger differently ("Hey, Ghost." / "hey ghost -"),
so matching ignores case and punctuation. Standard library only.
"""
import re

DEFAULT_TRIGGER = "hey ghost"


def _trigger_regex(trigger: str):
    words = [re.escape(w) for w in re.findall(r"\w+", trigger.lower())]
    if not words:
        words = [re.escape(w) for w in DEFAULT_TRIGGER.split()]
    # words separated by any punctuation/space, then optional punctuation before the question
    return re.compile(r"^\W*" + r"[\W_]+".join(words) + r"\b[\W_]*(.*)$", re.IGNORECASE | re.DOTALL)


def extract_question(text: str, trigger: str = DEFAULT_TRIGGER, always: bool = False):
    """Return the question to answer, or None if this phrase should just be dictated.

    Returns "" if only the trigger was spoken (nothing to answer - the caller should
    ignore the phrase rather than dictate it). always=True treats every phrase as a
    question (the trigger prefix is still stripped if the speaker said it).
    """
    if not text or not text.strip():
        return None
    m = _trigger_regex(trigger).match(text.strip())
    if m:
        return m.group(1).strip()
    return text.strip() if always else None
