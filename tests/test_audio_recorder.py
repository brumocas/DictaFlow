"""Tests for AudioRecorder pure-logic paths (no real audio device)."""

import wave

import numpy as np

from audio_recorder import AudioRecorder


def test_stop_without_start_returns_none():
    rec = AudioRecorder()
    assert rec.stop_recording() is None


def test_is_recording_default_false():
    assert AudioRecorder().is_recording() is False


def test_save_wav_roundtrip(tmp_path):
    rec = AudioRecorder(sample_rate=16000, channels=1)
    data = (np.array([0.0, 0.5, -0.5, 1.0]) * 32767).astype(np.int16)
    out = tmp_path / "clip.wav"
    rec.save_wav(data, str(out))

    with wave.open(str(out), "rb") as wf:
        assert wf.getnchannels() == 1
        assert wf.getframerate() == 16000
        assert wf.getsampwidth() == 2
        frames = wf.readframes(wf.getnframes())
    restored = np.frombuffer(frames, dtype=np.int16)
    np.testing.assert_array_equal(restored, data)
