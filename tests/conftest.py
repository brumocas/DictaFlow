"""Shared pytest fixtures and import-time stubs for DictaFlow tests.

Several DictaFlow modules import hardware/GUI libraries at module load time
(``sounddevice`` needs the PortAudio system library; ``pynput`` needs a display
server). Those aren't available in CI or headless environments, so we install
lightweight stand-ins in ``sys.modules`` *before* the modules under test are
imported. This lets the pure-logic code be unit-tested anywhere.
"""

import sys
import types
from pathlib import Path
from unittest.mock import MagicMock

# Make the project root importable regardless of where pytest is invoked from.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))


def _install_stub(name: str, module: types.ModuleType) -> None:
    sys.modules.setdefault(name, module)


# --- sounddevice ----------------------------------------------------------
_sd = types.ModuleType("sounddevice")
_sd.InputStream = MagicMock(name="InputStream")
_install_stub("sounddevice", _sd)


# --- pynput (keyboard) ----------------------------------------------------
_pynput = types.ModuleType("pynput")
_keyboard = types.ModuleType("pynput.keyboard")


class _Key:
    """Minimal stand-in for pynput.keyboard.Key enum members."""

    def __init__(self, name):
        self.name = name

    def __repr__(self):
        return f"Key.{self.name}"


# Provide the specific Key members KeyboardHandler references.
for _kname in (
    "alt_l", "alt_r", "ctrl_l", "ctrl_r", "shift_l", "shift_r",
    "cmd_l", "cmd_r", "enter", "tab", "ctrl",
):
    setattr(_Key, _kname, _Key(_kname))

_keyboard.Key = _Key
_keyboard.Listener = MagicMock(name="Listener")
_keyboard.Controller = MagicMock(name="Controller")
_pynput.keyboard = _keyboard
_install_stub("pynput", _pynput)
_install_stub("pynput.keyboard", _keyboard)
