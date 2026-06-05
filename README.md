# DictaFlow

Real-Time Speech-to-Text Transcription Tool with automatic text insertion.

## Features

- 🎙️ **Push-to-Talk Recording**: Press and hold Alt+W to record, release to transcribe
- ⌨️ **Automatic Text Insertion**: Transcribed text automatically appears at cursor position
- 🚀 **GPU Acceleration**: CUDA on Linux/Windows (NVIDIA) and MLX on Apple Silicon Macs
- 🔧 **Configurable**: YAML-based configuration for all settings
- 📱 **Visual Feedback**: Desktop notifications with a transcription preview
- 🖥️ **System Tray**: Optional tray icon to start/stop dictation and quit
- 📦 **Cross-Platform**: Runs on Linux, Windows, and macOS — prebuilt executables available

## Requirements

- Python 3.11+ (only needed to run from source)
- CUDA 13.0+ (optional, Linux + NVIDIA, for GPU acceleration)
- Microphone access

## Download (no Python required)

Prebuilt executables for **Linux, Windows, and macOS** are published on the
[Releases page](https://github.com/brumocas/DictaFlow/releases). Download the
binary for your OS, place `config.yaml` next to it (a default is bundled), and run it.

## Installation

1. Clone the repository:
```bash
git clone https://github.com/brumocas/DictaFlow.git
cd DictaFlow
```

2. Create and activate virtual environment:
```bash
python3 -m venv dicta_env
source dicta_env/bin/activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Configure settings in `config.yaml`

## Usage

CLI mode (blocking, Ctrl+C to quit):
```bash
python main.py
```

System tray mode (Start/Stop/Quit from a tray icon):
```bash
python main.py --tray
```

Custom config:
```bash
python main.py --config custom_config.yaml
```

Press and hold **Alt+W** to record, release to transcribe.

## Configuration

Edit `config.yaml` to customize:
- Model size (tiny, base, small, medium, large-v2, large-v3)
- Device (cpu or cuda)
- Keyboard shortcuts
- Text insertion settings

## Building executables

Single-file executables are built with [PyInstaller](https://pyinstaller.org):

```bash
pip install pyinstaller
pyinstaller dictaflow.spec
# -> dist/dictaflow  (dist/dictaflow.exe on Windows)
```

Executables are built automatically for Linux, Windows, and macOS by GitHub
Actions **whenever code is merged to `main`** (see `.github/workflows/release.yml`).
Pushing a `v*` tag does the same build **and** publishes a GitHub Release with the
binaries attached:

```bash
git tag v1.0.0
git push origin v1.0.0
```

## Platform notes

- **Linux**: requires PortAudio (`sudo apt install portaudio19-dev`) and an X11/Wayland
  session for keyboard simulation. CUDA paths are auto-configured.
- **Windows**: CUDA setup is skipped; uses CUDA if available, else CPU.
- **macOS**: On Apple Silicon, `device: auto` uses **MLX** GPU acceleration
  (`mlx-whisper`, installed automatically via a platform marker); Intel Macs and
  setups without MLX fall back to faster-whisper on CPU. Grant the app
  **Accessibility** and **Microphone** permissions in System Settings → Privacy.