"""Tests for the Config loader/validator."""

import textwrap

import pytest

from config import Config


def write_config(tmp_path, body: str):
    p = tmp_path / "config.yaml"
    p.write_text(textwrap.dedent(body))
    return str(p)


VALID = """
audio:
  sample_rate: 16000
  channels: 1
  output_file: out.wav
model:
  size: base
  device: auto
  compute_type: int8
  language: en
  beam_size: 5
keyboard:
  modifier_key: alt
  trigger_key: w
text_insertion:
  enabled: true
  method: direct
notifications:
  enabled: true
  preview_length: 100
"""


def test_loads_valid_config(tmp_path):
    cfg = Config(write_config(tmp_path, VALID))
    assert cfg.model["size"] == "base"
    assert cfg.audio["sample_rate"] == 16000
    assert cfg.keyboard["modifier_key"] == "alt"


def test_missing_section_raises(tmp_path):
    body = "model:\n  size: base\n  device: cpu\n  compute_type: int8\n"
    with pytest.raises(ValueError, match="audio"):
        Config(write_config(tmp_path, body))


@pytest.mark.parametrize("bad", ["huge", "Base", "large"])
def test_invalid_model_size_raises(tmp_path, bad):
    with pytest.raises(ValueError, match="model size"):
        Config(write_config(tmp_path, VALID.replace("size: base", f"size: {bad}")))


def test_invalid_device_raises(tmp_path):
    with pytest.raises(ValueError, match="device"):
        Config(write_config(tmp_path, VALID.replace("device: auto", "device: gpu")))


def test_invalid_compute_type_raises(tmp_path):
    with pytest.raises(ValueError, match="compute type"):
        Config(write_config(tmp_path, VALID.replace("compute_type: int8", "compute_type: int4")))


def test_get_dotted_path(tmp_path):
    cfg = Config(write_config(tmp_path, VALID))
    assert cfg.get("text_insertion.method") == "direct"
    assert cfg.get("notifications.preview_length") == 100


def test_get_missing_returns_default(tmp_path):
    cfg = Config(write_config(tmp_path, VALID))
    assert cfg.get("nope.nada", "fallback") == "fallback"
    assert cfg.get("model.nonexistent") is None


def test_missing_file_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        Config(str(tmp_path / "does_not_exist.yaml"))
