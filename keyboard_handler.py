#!/usr/bin/env python3
"""
Keyboard Handler Module
Handles keyboard events for recording trigger
"""

from pynput import keyboard
from typing import Callable, Optional


class KeyboardHandler:
    """Keyboard event handler for recording triggers."""
    
    # Key mapping
    MODIFIER_KEYS = {
        "alt": [keyboard.Key.alt_l, keyboard.Key.alt_r],
        "ctrl": [keyboard.Key.ctrl_l, keyboard.Key.ctrl_r],
        "shift": [keyboard.Key.shift_l, keyboard.Key.shift_r],
        "super": [keyboard.Key.cmd_l, keyboard.Key.cmd_r],
    }
    
    def __init__(
        self,
        modifier_key: str = "alt",
        trigger_key: str = "w",
        on_start: Optional[Callable] = None,
        on_stop: Optional[Callable] = None
    ):
        """
        Initialize keyboard handler.
        
        Args:
            modifier_key: Modifier key name ("alt", "ctrl", "shift", "super")
            trigger_key: Trigger key character (e.g., "w")
            on_start: Callback function when recording should start
            on_stop: Callback function when recording should stop
        """
        self.modifier_key = modifier_key.lower()
        self.trigger_key = trigger_key.lower()
        self.on_start = on_start
        self.on_stop = on_stop
        
        # State tracking
        self.modifier_pressed = False
        self.trigger_pressed = False
        self.is_recording = False
        
        # Get modifier key objects
        if self.modifier_key not in self.MODIFIER_KEYS:
            raise ValueError(
                f"Invalid modifier key: {modifier_key}\n"
                f"Valid options: {', '.join(self.MODIFIER_KEYS.keys())}"
            )
        
        self.modifier_keys = self.MODIFIER_KEYS[self.modifier_key]
        self.listener = None
        # Virtual key code of the trigger key, captured on press so that the
        # matching release is recognised even when the OS reports a different
        # (or missing) `char` for the release event — a common pynput quirk when
        # a modifier such as Alt is held down.
        self._trigger_vk = None

    def _is_trigger(self, key) -> bool:
        """Return True if `key` is the configured trigger key.

        Matches on the typed character first, then falls back to the virtual
        key code captured at press time. The vk fallback is what makes the
        release reliable while a modifier is held.
        """
        char = getattr(key, "char", None)
        if char and char.lower() == self.trigger_key:
            return True
        vk = getattr(key, "vk", None)
        if vk is not None and self._trigger_vk is not None and vk == self._trigger_vk:
            return True
        return False

    def _stop_recording(self):
        """Transition out of the recording state and fire the stop callback."""
        if self.is_recording:
            self.is_recording = False
            if self.on_stop:
                self.on_stop()

    def _on_key_press(self, key):
        """Handle key press events."""
        try:
            # Check for modifier key
            if key in self.modifier_keys:
                self.modifier_pressed = True
            # Check for trigger key
            elif self._is_trigger(key):
                self.trigger_pressed = True
                # Remember the vk so the release matches even if its char differs.
                vk = getattr(key, "vk", None)
                if vk is not None:
                    self._trigger_vk = vk

            # Start recording when both keys are pressed
            if self.modifier_pressed and self.trigger_pressed and not self.is_recording:
                self.is_recording = True
                if self.on_start:
                    self.on_start()
        except AttributeError:
            pass

    def _on_key_release(self, key):
        """Handle key release events.

        Releasing *either* the modifier or the trigger ends the recording. This
        is intentional: while a modifier is held the trigger's release event can
        arrive with a different/empty char, so we must not depend solely on the
        trigger release to stop.
        """
        try:
            if key in self.modifier_keys:
                self.modifier_pressed = False
                self._stop_recording()
            elif self._is_trigger(key):
                self.trigger_pressed = False
                self._trigger_vk = None
                self._stop_recording()
        except AttributeError:
            pass
    
    def start(self):
        """Start listening for keyboard events."""
        self.listener = keyboard.Listener(
            on_press=self._on_key_press,
            on_release=self._on_key_release
        )
        self.listener.start()
    
    def stop(self):
        """Stop listening for keyboard events."""
        if self.listener:
            self.listener.stop()
    
    def join(self):
        """Wait for the listener thread to finish."""
        if self.listener:
            self.listener.join()

