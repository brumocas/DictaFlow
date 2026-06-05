#!/usr/bin/env python3
"""
Transcriber Module

Handles audio transcription with a pluggable backend:

  * faster-whisper  — CPU everywhere, CUDA on Linux/Windows + NVIDIA
  * mlx-whisper      — Apple Silicon (macOS arm64) GPU acceleration

The active backend is chosen from the configured ``device`` (``auto`` by
default) with a safe fallback to faster-whisper on CPU if the preferred
backend is unavailable. The public ``transcribe()`` contract is identical
regardless of backend.
"""

import contextlib
import io
import platform
from typing import Tuple


def _is_apple_silicon() -> bool:
    """True when running on an Apple Silicon (arm64) Mac."""
    return platform.system() == "Darwin" and platform.machine() in ("arm64", "aarch64")


def _mlx_available() -> bool:
    """True when mlx-whisper can be imported (only installable on Apple Silicon)."""
    try:
        import mlx_whisper  # noqa: F401
        return True
    except Exception:
        return False


# Map faster-whisper model sizes to the Hugging Face MLX community repos.
_MLX_MODEL_REPOS = {
    "tiny": "mlx-community/whisper-tiny",
    "base": "mlx-community/whisper-base",
    "small": "mlx-community/whisper-small",
    "medium": "mlx-community/whisper-medium",
    "large-v2": "mlx-community/whisper-large-v2",
    "large-v3": "mlx-community/whisper-large-v3",
}


class Transcriber:
    """Audio transcription using a Whisper model (faster-whisper or MLX)."""

    def __init__(self, model_size: str, device: str = "auto", compute_type: str = "int8"):
        """
        Initialize transcriber.

        Args:
            model_size: Model size (tiny, base, small, medium, large-v2, large-v3)
            device: "auto", "cpu", "cuda", or "mlx".
                    "auto" selects MLX on Apple Silicon, otherwise CPU/CUDA.
            compute_type: faster-whisper compute type ("int8", "float16", "float32").
                          Ignored by the MLX backend.
        """
        self.model_size = model_size
        self.device = device
        self.compute_type = compute_type
        self.backend = None          # "mlx" or "faster-whisper"
        self.model = None            # faster-whisper model (None for MLX)
        self._mlx_repo = None        # resolved MLX model repo (None for faster-whisper)
        self._load_model()

    # ------------------------------------------------------------------ loading
    def _resolve_backend(self) -> str:
        """Decide which backend to use based on device + platform capabilities."""
        device = (self.device or "auto").lower()

        if device == "mlx":
            return "mlx"
        if device == "auto" and _is_apple_silicon() and _mlx_available():
            return "mlx"
        return "faster-whisper"

    def _load_model(self):
        """Load the model for the resolved backend, with CPU fallback."""
        backend = self._resolve_backend()

        if backend == "mlx":
            if self._load_mlx_model():
                return
            # MLX requested/auto but unavailable — fall back gracefully.
            print("⚠️  MLX backend unavailable, falling back to faster-whisper (CPU)...")

        self._load_faster_whisper_model()

    def _load_mlx_model(self) -> bool:
        """Prepare the MLX backend. Returns True on success."""
        if not _mlx_available():
            return False
        try:
            import mlx_whisper  # noqa: F401
            self._mlx_repo = _MLX_MODEL_REPOS.get(
                self.model_size, "mlx-community/whisper-base"
            )
            self.backend = "mlx"
            print(f"✅ MLX model ready ({self._mlx_repo}) — Apple Silicon acceleration!")
            return True
        except Exception as e:
            print(f"⚠️  Could not initialize MLX backend: {e}")
            return False

    def _load_faster_whisper_model(self):
        """Load a faster-whisper model with fallback to CPU/int8."""
        from faster_whisper import WhisperModel

        # On Apple Silicon or "auto"/"mlx", faster-whisper only supports CPU.
        device = self.device.lower()
        if device in ("auto", "mlx") or _is_apple_silicon():
            device = "cpu"
        compute_type = self.compute_type

        try:
            self.model = WhisperModel(self.model_size, device=device, compute_type=compute_type)
            self.backend = "faster-whisper"
            print(f"✅ Model loaded (faster-whisper, device={device})!")
        except ValueError as e:
            if "unsupported device" in str(e).lower():
                print("⚠️  Device not supported, falling back to CPU...")
                self.model = WhisperModel(self.model_size, device="cpu", compute_type="int8")
                self.backend = "faster-whisper"
                print("✅ Model loaded on CPU!")
            else:
                raise

    # -------------------------------------------------------------- transcribe
    def transcribe(
        self,
        audio_file: str,
        language: str = "en",
        beam_size: int = 5,
        verbose: bool = False
    ) -> Tuple[str, dict]:
        """
        Transcribe an audio file.

        Args:
            audio_file: Path to audio file
            language: Language code (e.g., "en", "es"); "auto" for auto-detect
            beam_size: Beam search size (faster-whisper only)
            verbose: Whether to show verbose output

        Returns:
            Tuple of (transcribed_text, info_dict)
        """
        print("📝 Transcribing...")
        if self.backend == "mlx":
            return self._transcribe_mlx(audio_file, language, verbose)
        return self._transcribe_faster_whisper(audio_file, language, beam_size, verbose)

    def _transcribe_mlx(self, audio_file: str, language: str, verbose: bool) -> Tuple[str, dict]:
        """Transcribe using mlx-whisper (Apple Silicon)."""
        import mlx_whisper

        result = mlx_whisper.transcribe(
            audio_file,
            path_or_hf_repo=self._mlx_repo,
            language=None if language == "auto" else language,
            verbose=verbose if verbose else None,
        )

        transcribed_text = (result.get("text") or "").strip()
        detected_language = result.get("language", language)

        print("✅ Transcription complete!")
        print(f"   Detected language: {detected_language}")
        print(f"   Transcribed text: {transcribed_text}")
        print("-" * 60)

        return transcribed_text, {
            "language": detected_language,
            "language_probability": 1.0,
        }

    def _transcribe_faster_whisper(
        self, audio_file: str, language: str, beam_size: int, verbose: bool
    ) -> Tuple[str, dict]:
        """Transcribe using faster-whisper (CPU/CUDA)."""
        # Suppress output during transcription if not verbose
        if not verbose:
            stdout_redirect = contextlib.redirect_stdout(io.StringIO())
            stderr_redirect = contextlib.redirect_stderr(io.StringIO())
        else:
            stdout_redirect = contextlib.nullcontext()
            stderr_redirect = contextlib.nullcontext()

        with stdout_redirect, stderr_redirect:
            try:
                segments, info = self.model.transcribe(
                    audio_file,
                    beam_size=beam_size,
                    language=language if language != "auto" else None,
                    verbose=verbose
                )
            except TypeError:
                # verbose parameter might not be available in some versions
                segments, info = self.model.transcribe(
                    audio_file,
                    beam_size=beam_size,
                    language=language if language != "auto" else None
                )

        # Collect text from segments
        text_parts = []
        try:
            for segment in segments:
                text = segment.text.strip()
                if text:
                    text_parts.append(text)
        except RuntimeError as e:
            error_msg = str(e)
            if "libcublas.so.12" in error_msg or "cublas" in error_msg.lower():
                print("\n❌ CUDA Library Error:")
                print("   faster-whisper requires libcublas.so.12 but your system has CUDA 13.0")
                print("   Run the setup script to create compatibility symlink:")
                print("   ./setup_cuda_libs.sh")
                print("   Or manually create: sudo ln -s /usr/local/cuda-13.0/targets/x86_64-linux/lib/libcublas.so.13 /usr/local/cuda-13.0/targets/x86_64-linux/lib/libcublas.so.12")
                raise RuntimeError("CUDA library compatibility issue. See instructions above.") from e
            raise

        transcribed_text = " ".join(text_parts).strip()

        print("✅ Transcription complete!")
        print(f"   Detected language: {info.language} (probability: {info.language_probability:.2f})")
        print(f"   Transcribed text: {transcribed_text}")
        print("-" * 60)

        return transcribed_text, {
            'language': info.language,
            'language_probability': info.language_probability
        }
