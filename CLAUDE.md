# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

DictaFlow is a Python-based real-time speech-to-text transcription tool that functions as a push-to-talk dictation utility. It captures audio via keyboard shortcut (Alt+W by default), transcribes it using OpenAI's Whisper model via faster-whisper, and automatically inserts the transcribed text at the cursor position.

## Development Commands

```bash
# Setup virtual environment and install dependencies
python3 -m venv dicta_env
source dicta_env/bin/activate
pip install -r requirements.txt

# Run the application (CLI / blocking)
python main.py

# Run with a system tray icon (Start/Stop/Quit)
python main.py --tray

# Run with custom configuration
python main.py --config custom_config.yaml

# Build a single-file executable (Linux/Windows/macOS)
pip install pyinstaller
pyinstaller dictaflow.spec   # -> dist/dictaflow
```

**Note:** There are no test or lint commands configured. Executables are built for
Linux/Windows/macOS via `.github/workflows/release.yml` on every merge to `main`
(and on `v*` tags, which additionally publish a GitHub Release). PRs do not build.

## Architecture

The application follows a modular architecture with clear separation of concerns:

```
main.py (TranscriptionApp - Orchestrator)
    ├── config.py        → Loads and validates config.yaml
    ├── keyboard_handler.py → Monitors Alt+W trigger via pynput
    ├── audio_recorder.py   → Captures audio via sounddevice (16kHz, mono)
    ├── transcriber.py      → Whisper via faster-whisper (CPU/CUDA) or MLX (Apple Silicon)
    ├── text_inserter.py    → Types text at cursor via pynput
    ├── notifier.py         → Desktop notifications via desktop-notifier
    └── tray.py             → Optional system tray icon (pystray) wrapping the app

version.py    → Single source of truth for the app version
dictaflow.spec → PyInstaller build spec (bundles config.yaml + hidden imports)
```

`main()` supports `--tray` (system tray) and `--config`. The `TranscriptionApp`
exposes `start_listening()`, `stop_listening()`, `is_listening()`, and `shutdown()`
so the tray (or any frontend) can control the recording lifecycle without blocking.
`setup_cuda_library_path()` is a no-op on non-Linux platforms for portability.

### Component Responsibilities

- **TranscriptionApp (main.py)**: Orchestrates lifecycle, initializes components, handles recording workflow
- **Config (config.py)**: YAML parsing, validation (model sizes, devices, compute types)
- **KeyboardHandler**: Callback-based keyboard events with configurable modifier+trigger
- **AudioRecorder**: Thread-safe audio capture with lock-protected state and frame buffer
- **Transcriber**: Pluggable backend — faster-whisper (CPU/CUDA) or mlx-whisper (Apple Silicon), selected from `device` (`auto` by default) with automatic CPU fallback
- **TextInserter**: Two insertion methods - direct typing or clipboard paste
- **Notifier**: Desktop notifications with fallback to notify-send CLI

### Data Flow

1. KeyboardHandler detects modifier+trigger press → calls `on_start` callback
2. AudioRecorder captures audio in real-time callback
3. On release, audio saved to temp WAV file
4. Transcriber processes via Whisper, returns text + metadata
5. TextInserter types transcribed text at cursor position
6. Temp file cleaned up

### Thread Safety

- AudioRecorder uses `threading.Lock()` for state and frame buffer
- KeyboardHandler uses pynput's thread-safe listener
- Transcriber is read-only after initialization

## Configuration

All settings in `config.yaml`:

- **model.size**: tiny, base, small, medium, large-v2, large-v3
- **model.device**: auto (MLX on Apple Silicon, else CPU), cpu, cuda, mlx
- **model.compute_type**: int8, float16, float32
- **keyboard.modifier_key**: alt, ctrl, shift, super
- **text_insertion.method**: direct (character-by-character), clipboard (Ctrl+V)
- **notifications.enabled**: enable/disable desktop notifications

## Key Dependencies

- **faster-whisper**: Whisper model via CTranslate2 backend
- **sounddevice**: Cross-platform audio I/O
- **pynput**: Keyboard monitoring and simulation (requires X11/Wayland display)
- **PyYAML**: Configuration parsing
- **desktop-notifier**: Desktop notifications (falls back to notify-send CLI)

## Platform Notes

Cross-platform: Linux, Windows, and macOS. pynput requires a display server
(X11/Wayland on Linux; macOS needs Accessibility permission).

- **Linux/Windows + NVIDIA**: optional CUDA acceleration (`setup_cuda_library_path()`
  is Linux-only and a no-op elsewhere); falls back to CPU automatically.
- **macOS Apple Silicon**: MLX acceleration via `mlx-whisper` (installed through a
  platform marker in requirements.txt); falls back to faster-whisper/CPU if absent.
- Python 3.11+ required (only for running from source — release binaries are standalone).

<!-- gitnexus:start -->
# GitNexus — Code Intelligence

This project is indexed by GitNexus as **DictaFlow** (388 symbols, 588 relationships, 13 execution flows). Use the GitNexus MCP tools to understand code, assess impact, and navigate safely.

> If any GitNexus tool warns the index is stale, run `npx gitnexus analyze` in terminal first.

## Always Do

- **MUST run impact analysis before editing any symbol.** Before modifying a function, class, or method, run `gitnexus_impact({target: "symbolName", direction: "upstream"})` and report the blast radius (direct callers, affected processes, risk level) to the user.
- **MUST run `gitnexus_detect_changes()` before committing** to verify your changes only affect expected symbols and execution flows.
- **MUST warn the user** if impact analysis returns HIGH or CRITICAL risk before proceeding with edits.
- When exploring unfamiliar code, use `gitnexus_query({query: "concept"})` to find execution flows instead of grepping. It returns process-grouped results ranked by relevance.
- When you need full context on a specific symbol — callers, callees, which execution flows it participates in — use `gitnexus_context({name: "symbolName"})`.

## Never Do

- NEVER edit a function, class, or method without first running `gitnexus_impact` on it.
- NEVER ignore HIGH or CRITICAL risk warnings from impact analysis.
- NEVER rename symbols with find-and-replace — use `gitnexus_rename` which understands the call graph.
- NEVER commit changes without running `gitnexus_detect_changes()` to check affected scope.

## Resources

| Resource | Use for |
|----------|---------|
| `gitnexus://repo/DictaFlow/context` | Codebase overview, check index freshness |
| `gitnexus://repo/DictaFlow/clusters` | All functional areas |
| `gitnexus://repo/DictaFlow/processes` | All execution flows |
| `gitnexus://repo/DictaFlow/process/{name}` | Step-by-step execution trace |

## CLI

| Task | Read this skill file |
|------|---------------------|
| Understand architecture / "How does X work?" | `.claude/skills/gitnexus/gitnexus-exploring/SKILL.md` |
| Blast radius / "What breaks if I change X?" | `.claude/skills/gitnexus/gitnexus-impact-analysis/SKILL.md` |
| Trace bugs / "Why is X failing?" | `.claude/skills/gitnexus/gitnexus-debugging/SKILL.md` |
| Rename / extract / split / refactor | `.claude/skills/gitnexus/gitnexus-refactoring/SKILL.md` |
| Tools, resources, schema reference | `.claude/skills/gitnexus/gitnexus-guide/SKILL.md` |
| Index, status, clean, wiki CLI commands | `.claude/skills/gitnexus/gitnexus-cli/SKILL.md` |

<!-- gitnexus:end -->
