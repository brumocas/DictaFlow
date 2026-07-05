"""Tests for TextInserter text-shaping logic (capitalization, periods, typing)."""

from unittest.mock import MagicMock

from text_inserter import TextInserter


def make_inserter(**kwargs):
    # typing_delay=0 keeps tests fast. The shared pynput Controller stub from
    # conftest is replaced with a fresh per-instance mock so type() call counts
    # don't leak between tests.
    kwargs.setdefault("typing_delay", 0)
    ti = TextInserter(**kwargs)
    ti.keyboard = MagicMock(name="Controller")
    return ti


def typed_chars(inserter):
    """Reconstruct the characters passed to keyboard.type()."""
    return "".join(call.args[0] for call in inserter.keyboard.type.call_args_list)


def test_auto_capitalize_first_letter():
    ti = make_inserter(auto_capitalize=True)
    ti.insert_text("hello world")
    assert typed_chars(ti) == "Hello world"


def test_no_capitalize_when_disabled():
    ti = make_inserter(auto_capitalize=False)
    ti.insert_text("hello")
    assert typed_chars(ti) == "hello"


def test_add_period_appends():
    ti = make_inserter(auto_capitalize=False)
    ti.insert_text("done", add_period=True)
    assert typed_chars(ti) == "done."


def test_add_period_skipped_if_already_punctuated():
    ti = make_inserter(auto_capitalize=False)
    ti.insert_text("done!", add_period=True)
    assert typed_chars(ti) == "done!"


def test_empty_text_types_nothing():
    ti = make_inserter()
    ti.insert_text("")
    ti.insert_text("   ")
    assert ti.keyboard.type.call_count == 0


def test_single_char_capitalizes():
    ti = make_inserter(auto_capitalize=True)
    ti.insert_text("a")
    assert typed_chars(ti) == "A"
