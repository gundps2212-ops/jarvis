"""Adapted keyboard helpers from Theycallmeinsane/jarvis (MIT).
Copyright (c) 2026 Muhammad (Theycallmeinsane).
Only explicit allowlisted Windows actions are exposed by this adapter.
"""
import ctypes
import os
import re
import time
from voice import WAKE
user32 = ctypes.windll.user32 if os.name == "nt" else None

VK = {
    "ctrl": 0x11, "control": 0x11, "shift": 0x10, "alt": 0x12, "win": 0x5B, "windows": 0x5B,
    "tab": 0x09, "enter": 0x0D, "return": 0x0D, "esc": 0x1B, "escape": 0x1B, "space": 0x20,
    "backspace": 0x08, "delete": 0x2E, "del": 0x2E, "insert": 0x2D, "home": 0x24, "end": 0x23,
    "pageup": 0x21, "pagedown": 0x22, "left": 0x25, "up": 0x26, "right": 0x27, "down": 0x28,
    "printscreen": 0x2C, "prtsc": 0x2C, "capslock": 0x14, "menu": 0x5D,
    "volumeup": 0xAF, "volumedown": 0xAE, "mute": 0xAD, "playpause": 0xB3,
    **{f"f{i}": 0x6F + i for i in range(1, 25)},
    ".": 0xBE, ",": 0xBC, "-": 0xBD, "=": 0xBB, ";": 0xBA, "/": 0xBF, "`": 0xC0,
    "[": 0xDB, "]": 0xDD, "\\": 0xDC, "'": 0xDE,
}
EXTENDED = {0x25, 0x26, 0x27, 0x28, 0x2D, 0x2E, 0x24, 0x23, 0x21, 0x22, 0x5B, 0x5D}


def parse_keys(combo: str) -> list[int]:
    """'ctrl+shift+esc' -> virtual key codes, modifiers first."""
    codes = []
    for part in re.split(r"\s*\+\s*", combo.strip().lower()):
        part = part.replace(" ", "")
        if part in VK:
            codes.append(VK[part])
        elif len(part) == 1 and part.isalnum():
            codes.append(ord(part.upper()))
        else:
            raise ValueError(f"unknown key {part!r}")
    return codes


def send_keys(combo: str):
    codes = parse_keys(combo)
    for vk in codes:
        user32.keybd_event(vk, 0, 1 if vk in EXTENDED else 0, 0)
        time.sleep(0.01)
    for vk in reversed(codes):
        user32.keybd_event(vk, 0, (1 if vk in EXTENDED else 0) | 2, 0)
        time.sleep(0.01)



ACTIONS = {
    "volume up": "volumeup", "increase volume": "volumeup", "आवाज वाढव": "volumeup",
    "volume down": "volumedown", "decrease volume": "volumedown", "आवाज कमी कर": "volumedown",
    "mute system": "mute", "mute laptop": "mute",
    "show desktop": "win+d", "डेस्कटॉप दाखव": "win+d",
    "switch window": "alt+tab", "switch app": "alt+tab",
    "open task view": "win+tab",
}
SETTINGS = {"open wifi settings": "network-wifi", "open bluetooth settings": "bluetooth",
            "open display settings": "display", "open sound settings": "sound",
            "open battery settings": "batterysaver", "open microphone settings": "privacy-microphone"}

def windows_action(words):
    s = " ".join(re.sub(r"[,.!?।]+", " ", words.casefold()).split())
    s = re.sub(r"^" + WAKE + r"\s+", "", s)
    if s in ACTIONS:
        return "keys", ACTIONS[s]
    if s in SETTINGS:
        return "settings", SETTINGS[s]
    return None

def execute(action):
    if os.name != "nt":
        raise RuntimeError("Windows only")
    kind, target = action
    if kind == "keys" and target in ACTIONS.values():
        send_keys(target)
    elif kind == "settings" and target in SETTINGS.values():
        os.startfile("ms-settings:" + target)
    else:
        raise ValueError("Unsupported action")
