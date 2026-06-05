# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller spec for DictaFlow.

Builds a single-file executable that bundles config.yaml and the hidden
imports needed by faster-whisper, pystray and the audio/keyboard backends.

Build locally with:
    pyinstaller dictaflow.spec
The output appears in dist/dictaflow (or dist/dictaflow.exe on Windows).
"""

import sys
from PyInstaller.utils.hooks import collect_submodules, collect_data_files

block_cipher = None

# config.yaml ships alongside the binary so users can edit it.
datas = [("config.yaml", ".")]

# faster-whisper / ctranslate2 / tokenizers pull in data + dynamic submodules.
datas += collect_data_files("faster_whisper")

hiddenimports = []
hiddenimports += collect_submodules("faster_whisper")
hiddenimports += collect_submodules("ctranslate2")
# pystray selects a platform backend at runtime; make sure they are all present.
hiddenimports += collect_submodules("pystray")

# The MLX backend only exists on macOS arm64. Collect it when available so the
# macOS build bundles it; on Linux/Windows this is silently skipped.
if sys.platform == "darwin":
    try:
        hiddenimports += collect_submodules("mlx_whisper")
        hiddenimports += collect_submodules("mlx")
        datas += collect_data_files("mlx_whisper")
    except Exception:
        pass

a = Analysis(
    ["main.py"],
    pathex=[],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name="dictaflow",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,  # keep a console so CLI output and Ctrl+C work
    disable_windowed_traceback=False,
    argv_emulation=True if sys.platform == "darwin" else False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
