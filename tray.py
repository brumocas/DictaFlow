#!/usr/bin/env python3
"""
System Tray Interface for DictaFlow

Provides a cross-platform (Linux / Windows / macOS) tray icon with a menu to
start/stop dictation and quit the app. The actual recording/transcription work
is delegated to a TranscriptionApp instance.
"""

import threading

try:
    import pystray
    from pystray import MenuItem as Item
    from PIL import Image, ImageDraw
    HAS_TRAY = True
except Exception:  # pragma: no cover - import guard
    HAS_TRAY = False

from version import __version__


# Colors for the two states (R, G, B)
_COLOR_LISTENING = (46, 204, 113)   # green  — actively listening for the shortcut
_COLOR_PAUSED = (149, 165, 166)     # gray   — paused


def _make_icon_image(color, size: int = 64):
    """Render a simple circular microphone-style glyph in the given color."""
    image = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    pad = size // 8
    draw.ellipse([pad, pad, size - pad, size - pad], fill=color)
    # Mic body (rounded rectangle) in white
    cx = size // 2
    body_w = size // 5
    draw.rounded_rectangle(
        [cx - body_w, size // 4, cx + body_w, size * 5 // 8],
        radius=body_w, fill=(255, 255, 255, 255),
    )
    # Mic stand
    draw.line([cx, size * 5 // 8, cx, size * 3 // 4], fill=(255, 255, 255, 255), width=size // 16)
    draw.line([cx - body_w, size * 3 // 4, cx + body_w, size * 3 // 4],
              fill=(255, 255, 255, 255), width=size // 16)
    return image


class DictaFlowTray:
    """Wraps a TranscriptionApp with a pystray system tray icon."""

    def __init__(self, app):
        self.app = app
        self._icon = None
        self._img_listening = _make_icon_image(_COLOR_LISTENING)
        self._img_paused = _make_icon_image(_COLOR_PAUSED)

    # --- menu state helpers -------------------------------------------------
    def _is_listening(self) -> bool:
        return self.app.is_listening()

    def _toggle(self, icon, item):
        if self._is_listening():
            self.app.stop_listening()
        else:
            self.app.start_listening()
        self._refresh()

    def _refresh(self):
        if self._icon is not None:
            self._icon.icon = self._img_listening if self._is_listening() else self._img_paused
            self._icon.title = self._title()
            self._icon.update_menu()

    def _title(self) -> str:
        state = "Listening" if self._is_listening() else "Paused"
        return f"DictaFlow {state} — hold {self.app.shortcut_label} to dictate"

    def _quit(self, icon, item):
        self.app.shutdown()
        icon.stop()

    def _build_menu(self):
        return pystray.Menu(
            Item(
                lambda item: "Pause dictation" if self._is_listening() else "Start dictation",
                self._toggle,
            ),
            Item(f"Shortcut: {self.app.shortcut_label}", None, enabled=False),
            pystray.Menu.SEPARATOR,
            Item(f"DictaFlow v{__version__}", None, enabled=False),
            Item("Quit", self._quit),
        )

    def run(self):
        """Start listening and run the tray icon loop (blocking)."""
        # Begin in the listening state so the shortcut works immediately.
        self.app.print_banner()
        self.app.start_listening()

        self._icon = pystray.Icon(
            "DictaFlow",
            icon=self._img_listening,
            title=self._title(),
            menu=self._build_menu(),
        )
        # run() blocks on the platform event loop until icon.stop() is called.
        self._icon.run()


def run_tray(app):
    """Entry point used by main.py --tray. Falls back to CLI if tray is unavailable."""
    if not HAS_TRAY:
        print("⚠️  System tray dependencies (pystray, Pillow) not available.")
        print("    Falling back to CLI mode. Install with: pip install pystray Pillow")
        app.run()
        return

    DictaFlowTray(app).run()
