from __future__ import annotations

import ctypes
import time
from ctypes import wintypes

# Win32 SendInput constants
INPUT_KEYBOARD = 1
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_SCANCODE = 0x0008

# Scan codes for supported keys (Set 1)
_SCANCODES: dict[str, int] = {}

# F1–F10 (sequential), F11–F12 (non-sequential)
_f_keys = {1: 0x3B, 2: 0x3C, 3: 0x3D, 4: 0x3E, 5: 0x3F,
           6: 0x40, 7: 0x41, 8: 0x42, 9: 0x43, 10: 0x44,
           11: 0x57, 12: 0x58}
for n, sc in _f_keys.items():
    _SCANCODES[f"F{n}"] = sc

# 0–9
for n in range(10):
    _SCANCODES[str(n)] = {0: 0x0B, 1: 0x02, 2: 0x03, 3: 0x04, 4: 0x05,
                          5: 0x06, 6: 0x07, 7: 0x08, 8: 0x09, 9: 0x0A}[n]

# a–z
for i, c in enumerate(range(ord("a"), ord("z") + 1)):
    _SCANCODES[chr(c)] = {0: 0x1E, 1: 0x30, 2: 0x2E, 3: 0x20, 4: 0x12,
                          5: 0x21, 6: 0x22, 7: 0x23, 8: 0x17, 9: 0x24,
                          10: 0x25, 11: 0x26, 12: 0x32, 13: 0x31, 14: 0x18,
                          15: 0x19, 16: 0x10, 17: 0x13, 18: 0x1F, 19: 0x14,
                          20: 0x16, 21: 0x2F, 22: 0x11, 23: 0x2D,
                          24: 0x15, 25: 0x2C}[i]

_SCANCODES["space"] = 0x39

VALID_KEYS: frozenset[str] = frozenset(_SCANCODES.keys())


class _KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk", wintypes.WORD),
        ("wScan", wintypes.WORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong)),
    ]


class _INPUT_UNION(ctypes.Union):
    _fields_ = [("ki", _KEYBDINPUT)]


class _INPUT(ctypes.Structure):
    _fields_ = [("type", wintypes.DWORD), ("union", _INPUT_UNION)]


_send_input = ctypes.windll.user32.SendInput
_send_input.argtypes = (wintypes.UINT, ctypes.POINTER(_INPUT), wintypes.INT)
_send_input.restype = wintypes.UINT


def _make_input(scancode: int, key_up: bool) -> _INPUT:
    inp = _INPUT()
    inp.type = INPUT_KEYBOARD
    inp.union.ki.wScan = scancode
    inp.union.ki.dwFlags = KEYEVENTF_SCANCODE
    if key_up:
        inp.union.ki.dwFlags |= KEYEVENTF_KEYUP
    return inp


class KeySender:
    def __init__(self) -> None:
        pass

    def is_valid_key(self, key_name: str) -> bool:
        return key_name in VALID_KEYS

    def resolve_key_name(self, key_name: str) -> str:
        return key_name

    def send(self, key_name: str) -> None:
        if not self.is_valid_key(key_name):
            raise ValueError(f"不支持的按键: {key_name}")
        scancode = _SCANCODES[key_name]
        down = _make_input(scancode, key_up=False)
        up = _make_input(scancode, key_up=True)
        inputs = (_INPUT * 2)(down, up)
        _send_input(2, inputs, ctypes.sizeof(_INPUT))
        time.sleep(0.02)
