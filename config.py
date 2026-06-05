#!/usr/bin/env python3
"""
Configuration Management
Loads and validates configuration from config.yaml
"""

import yaml
import os
import sys
from pathlib import Path
from typing import Dict, Any


def _resolve_config_path(config_path: str) -> Path:
    """Locate config.yaml whether running from source or a PyInstaller bundle.

    Search order:
      1. The path as given (absolute or relative to CWD).
      2. Next to the executable / project root.
      3. The PyInstaller bundle dir (sys._MEIPASS) for the shipped default.
    """
    given = Path(config_path)
    if given.is_absolute() and given.exists():
        return given

    candidates = [given]

    # Directory of the running executable (frozen) or this source file.
    if getattr(sys, "frozen", False):
        candidates.append(Path(sys.executable).parent / config_path)
        meipass = getattr(sys, "_MEIPASS", None)
        if meipass:
            candidates.append(Path(meipass) / config_path)
    else:
        candidates.append(Path(__file__).parent / config_path)

    for candidate in candidates:
        if candidate.exists():
            return candidate

    # Nothing found; return the first candidate so the caller raises a clear error.
    return candidates[0]


class Config:
    """Configuration manager for the transcription tool."""
    
    def __init__(self, config_path: str = "config.yaml"):
        """
        Initialize configuration from YAML file.
        
        Args:
            config_path: Path to the configuration YAML file
        """
        self.config_path = config_path
        self.config = self._load_config()
        self._validate_config()
    
    def _load_config(self) -> Dict[str, Any]:
        """Load configuration from YAML file."""
        config_file = _resolve_config_path(self.config_path)

        if not config_file.exists():
            raise FileNotFoundError(
                f"Configuration file not found: {self.config_path}\n"
                "Please create config.yaml in the same directory."
            )
        
        with open(config_file, 'r') as f:
            config = yaml.safe_load(f)
        
        return config
    
    def _validate_config(self):
        """Validate configuration values."""
        # Validate audio settings
        if 'audio' not in self.config:
            raise ValueError("Missing 'audio' section in config.yaml")
        
        # Validate model settings
        if 'model' not in self.config:
            raise ValueError("Missing 'model' section in config.yaml")
        
        # Validate keyboard settings
        if 'keyboard' not in self.config:
            raise ValueError("Missing 'keyboard' section in config.yaml")
        
        # Validate model size
        valid_sizes = ["tiny", "base", "small", "medium", "large-v2", "large-v3"]
        if self.config['model']['size'] not in valid_sizes:
            raise ValueError(
                f"Invalid model size: {self.config['model']['size']}\n"
                f"Valid options: {', '.join(valid_sizes)}"
            )
        
        # Validate device
        valid_devices = ["auto", "cpu", "cuda", "mlx"]
        if self.config['model']['device'] not in valid_devices:
            raise ValueError(
                f"Invalid device: {self.config['model']['device']}\n"
                f"Valid options: {', '.join(valid_devices)}"
            )
        
        # Validate compute type
        valid_compute_types = ["int8", "float16", "float32"]
        if self.config['model']['compute_type'] not in valid_compute_types:
            raise ValueError(
                f"Invalid compute type: {self.config['model']['compute_type']}\n"
                f"Valid options: {', '.join(valid_compute_types)}"
            )
    
    @property
    def audio(self) -> Dict[str, Any]:
        """Get audio configuration."""
        return self.config.get('audio', {})
    
    @property
    def model(self) -> Dict[str, Any]:
        """Get model configuration."""
        return self.config.get('model', {})
    
    @property
    def keyboard(self) -> Dict[str, Any]:
        """Get keyboard configuration."""
        return self.config.get('keyboard', {})
    
    @property
    def app(self) -> Dict[str, Any]:
        """Get application configuration."""
        return self.config.get('app', {})

    @property
    def notifications(self) -> Dict[str, Any]:
        """Get notifications configuration."""
        return self.config.get('notifications', {})

    def get(self, key: str, default: Any = None) -> Any:
        """Get configuration value by key path (e.g., 'audio.sample_rate')."""
        keys = key.split('.')
        value = self.config
        
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        
        return value

