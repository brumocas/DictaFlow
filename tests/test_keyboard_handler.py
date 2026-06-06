"""Tests for KeyboardHandler push-to-talk logic.

Focus: the press/release state machine and the bug fix that makes the stop
event reliable while a modifier is held (vk fallback + modifier-release stops).
"""

import pytest

from keyboard_handler import KeyboardHandler
from pynput.keyboard import Key


class FakeKey:
    """Stand-in for a pynput key with a typed character and/or vk code."""

    def __init__(self, char=None, vk=None):
        if char is not None:
            self.char = char
        if vk is not None:
            self.vk = vk


def make_handler():
    started = []
    stopped = []
    h = KeyboardHandler(
        modifier_key="alt",
        trigger_key="w",
        on_start=lambda: started.append(True),
        on_stop=lambda: stopped.append(True),
    )
    return h, started, stopped


def test_invalid_modifier_raises():
    with pytest.raises(ValueError):
        KeyboardHandler(modifier_key="nope", trigger_key="w")


def test_press_both_starts_recording():
    h, started, stopped = make_handler()
    h._on_key_press(Key.alt_l)
    h._on_key_press(FakeKey(char="w", vk=25))
    assert h.is_recording is True
    assert started == [True]
    assert stopped == []


def test_trigger_only_does_not_start():
    h, started, _ = make_handler()
    h._on_key_press(FakeKey(char="w", vk=25))
    assert h.is_recording is False
    assert started == []


def test_release_trigger_stops_recording():
    h, _, stopped = make_handler()
    h._on_key_press(Key.alt_l)
    h._on_key_press(FakeKey(char="w", vk=25))
    h._on_key_release(FakeKey(char="w", vk=25))
    assert h.is_recording is False
    assert stopped == [True]


def test_release_modifier_stops_recording():
    """Releasing the modifier must end recording even if trigger stays down."""
    h, _, stopped = make_handler()
    h._on_key_press(Key.alt_l)
    h._on_key_press(FakeKey(char="w", vk=25))
    h._on_key_release(Key.alt_l)
    assert h.is_recording is False
    assert stopped == [True]


def test_release_trigger_with_changed_char_still_stops():
    """Regression: while Alt is held, the trigger release can report a different
    or missing char. The vk captured at press time must still match it."""
    h, _, stopped = make_handler()
    h._on_key_press(Key.alt_l)
    h._on_key_press(FakeKey(char="w", vk=25))
    # Release event arrives with no usable char but the same vk.
    h._on_key_release(FakeKey(char=None, vk=25))
    assert h.is_recording is False
    assert stopped == [True]


def test_no_double_start_while_recording():
    h, started, _ = make_handler()
    h._on_key_press(Key.alt_l)
    h._on_key_press(FakeKey(char="w", vk=25))
    # Pressing trigger again (key repeat) must not re-fire on_start.
    h._on_key_press(FakeKey(char="w", vk=25))
    assert started == [True]


def test_stop_only_fires_once():
    h, _, stopped = make_handler()
    h._on_key_press(Key.alt_l)
    h._on_key_press(FakeKey(char="w", vk=25))
    h._on_key_release(FakeKey(char="w", vk=25))
    # A spurious modifier release afterwards must not fire on_stop again.
    h._on_key_release(Key.alt_l)
    assert stopped == [True]
