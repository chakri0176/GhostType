import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from askmode import extract_question  # noqa: E402


def test_plain_dictation_is_not_a_question():
    assert extract_question("Please send the report by Friday.") is None


def test_trigger_extracts_question():
    assert extract_question("Hey Ghost, what is a mutex?") == "what is a mutex?"


def test_trigger_punctuation_variants():
    for t in ("hey ghost what is a mutex?", "Hey, ghost. What is a mutex?", "  HEY GHOST - what is a mutex?"):
        assert extract_question(t).lower().endswith("what is a mutex?"), t


def test_trigger_only_returns_empty_string():
    assert extract_question("Hey Ghost.") == ""
    assert extract_question("hey, ghost") == ""


def test_trigger_must_be_at_the_start():
    assert extract_question("I said hey ghost what is a mutex") is None


def test_word_boundary_not_prefix_match():
    assert extract_question("hey ghostwriter, draft this") is None


def test_always_mode_answers_everything():
    assert extract_question("what is a mutex?", always=True) == "what is a mutex?"
    assert extract_question("hey ghost what is a mutex?", always=True) == "what is a mutex?"


def test_empty_input():
    assert extract_question("") is None
    assert extract_question("   ", always=True) is None


def test_custom_trigger():
    assert extract_question("Computer, summarise this", trigger="computer") == "summarise this"
