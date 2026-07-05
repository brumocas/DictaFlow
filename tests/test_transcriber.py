"""Tests for the Transcriber backend selection and faster-whisper call.

Key regression: WhisperModel.transcribe() must be called WITHOUT a `verbose`
keyword, which faster-whisper does not accept.
"""

import sys
import types
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

import transcriber as transcriber_mod
from transcriber import Transcriber


class FakeSegment:
    def __init__(self, text):
        self.text = text


class FakeModel:
    """Records the kwargs it was called with and returns canned segments."""

    def __init__(self, segments):
        self._segments = segments
        self.calls = []

    def transcribe(self, audio_file, **kwargs):
        self.calls.append(kwargs)
        info = SimpleNamespace(language="en", language_probability=0.99)
        return iter(self._segments), info


@pytest.fixture
def fake_faster_whisper(monkeypatch):
    """Install a fake `faster_whisper` module so no real model is loaded."""
    mod = types.ModuleType("faster_whisper")
    mod.WhisperModel = MagicMock(name="WhisperModel")
    monkeypatch.setitem(sys.modules, "faster_whisper", mod)
    return mod


def make_transcriber(fake_faster_whisper, segments):
    """Build a Transcriber whose faster-whisper model is a FakeModel."""
    fake_model = FakeModel(segments)
    fake_faster_whisper.WhisperModel.return_value = fake_model
    t = Transcriber(model_size="base", device="cpu", compute_type="int8")
    return t, fake_model


def test_resolve_backend_cpu(fake_faster_whisper):
    t, _ = make_transcriber(fake_faster_whisper, [FakeSegment("hi")])
    assert t.backend == "faster-whisper"


def test_transcribe_does_not_pass_verbose(fake_faster_whisper):
    """Regression: the model call must never include a `verbose` kwarg."""
    t, model = make_transcriber(fake_faster_whisper, [FakeSegment("hello world")])
    text, info = t.transcribe("dummy.wav", language="en", beam_size=5, verbose=True)
    assert text == "hello world"
    assert len(model.calls) == 1
    assert "verbose" not in model.calls[0]
    assert model.calls[0]["beam_size"] == 5
    assert model.calls[0]["language"] == "en"


def test_transcribe_joins_segments_and_strips(fake_faster_whisper):
    t, _ = make_transcriber(
        fake_faster_whisper,
        [FakeSegment("  hello "), FakeSegment(" world  "), FakeSegment("  ")],
    )
    text, _ = t.transcribe("dummy.wav", language="en", beam_size=5)
    assert text == "hello world"


def test_transcribe_auto_language_passes_none(fake_faster_whisper):
    t, model = make_transcriber(fake_faster_whisper, [FakeSegment("x")])
    t.transcribe("dummy.wav", language="auto", beam_size=1)
    assert model.calls[0]["language"] is None


def test_mlx_repo_mapping():
    assert transcriber_mod._MLX_MODEL_REPOS["base"] == "mlx-community/whisper-base"
    assert transcriber_mod._MLX_MODEL_REPOS["large-v3"] == "mlx-community/whisper-large-v3"
