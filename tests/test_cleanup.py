import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from cleanup import clean_transcript  # noqa: E402


def test_empty():
    assert clean_transcript("") == ""
    assert clean_transcript("   ") == ""


def test_fillers_removed():
    assert clean_transcript("um so i think uh we should go") == "So i think we should go"


def test_repeats_collapsed():
    assert clean_transcript("the the plan is is ready") == "The plan is ready"


def test_aside_removed():
    assert clean_transcript("it works, you know, mostly") == "It works, mostly"


def test_capitalises_sentences():
    assert clean_transcript("hello there. how are you?") == "Hello there. How are you?"


def test_spacing_before_punctuation():
    assert clean_transcript("hello , world !") == "Hello, world!"


def test_real_words_untouched():
    assert clean_transcript("Ahmed hummed along") == "Ahmed hummed along"


def test_only_fillers_gives_empty():
    assert clean_transcript("um uh") == ""


def test_filler_removal_can_be_disabled():
    assert clean_transcript("um hello", remove_fillers=False) == "Um hello"
