"""Tests for Notifier preview formatting and disabled-state behavior."""

from notifier import Notifier


def test_disabled_notifier_sends_nothing():
    n = Notifier(enabled=False)
    assert n._send_notification("t", "m") is False


def test_preview_truncates_long_text(monkeypatch):
    n = Notifier(enabled=True)
    sent = {}

    def fake_send(title, message, urgency="normal"):
        sent["title"] = title
        sent["message"] = message
        return True

    monkeypatch.setattr(n, "_send_notification", fake_send)
    n.notify_transcription_complete("x" * 250, max_preview_length=100)
    # 100 chars + ellipsis
    assert sent["message"].endswith("…")
    assert len(sent["message"]) == 101


def test_preview_keeps_short_text(monkeypatch):
    n = Notifier(enabled=True)
    sent = {}
    monkeypatch.setattr(
        n, "_send_notification",
        lambda title, message, urgency="normal": sent.update(message=message) or True,
    )
    n.notify_transcription_complete("short text", max_preview_length=100)
    assert sent["message"] == "short text"


def test_empty_text_uses_wave_placeholder(monkeypatch):
    n = Notifier(enabled=True)
    sent = {}
    monkeypatch.setattr(
        n, "_send_notification",
        lambda title, message, urgency="normal": sent.update(message=message) or True,
    )
    n.notify_transcription_complete("", max_preview_length=100)
    assert sent["message"] == Notifier.WAVE_COMPLETE
