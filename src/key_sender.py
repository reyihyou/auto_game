from __future__ import annotations

import ctypes
import logging
import random
import time
from ctypes import wintypes

logger = logging.getLogger(__name__)

# Win32 constants
INPUT_KEYBOARD = 1
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_SCANCODE = 0x0008
KEYEVENTF_EXTENDEDKEY = 0x0001
WM_KEYDOWN = 0x0100
WM_KEYUP = 0x0101

# Virtual key codes
_VK_CODES: dict[str, int] = {}
for n in range(1, 13):
    _VK_CODES[f"F{n}"] = 0x6F + n  # VK_F1=0x70 .. VK_F12=0x7B
for n in range(10):
    _VK_CODES[str(n)] = 0x30 + n
for c in range(ord("a"), ord("z") + 1):
    _VK_CODES[chr(c)] = ord(chr(c).upper())
_VK_CODES["space"] = 0x20  # VK_SPACE

# Scan codes (Set 1)
_SCANCODES: dict[str, int] = {}
_f_keys = {1: 0x3B, 2: 0x3C, 3: 0x3D, 4: 0x3E, 5: 0x3F,
           6: 0x40, 7: 0x41, 8: 0x42, 9: 0x43, 10: 0x44,
           11: 0x57, 12: 0x58}
for n, sc in _f_keys.items():
    _SCANCODES[f"F{n}"] = sc
for n in range(10):
    _SCANCODES[str(n)] = {0: 0x0B, 1: 0x02, 2: 0x03, 3: 0x04, 4: 0x05,
                          5: 0x06, 6: 0x07, 7: 0x08, 8: 0x09, 9: 0x0A}[n]
for i, c in enumerate(range(ord("a"), ord("z") + 1)):
    _SCANCODES[chr(c)] = {0: 0x1E, 1: 0x30, 2: 0x2E, 3: 0x20, 4: 0x12,
                          5: 0x21, 6: 0x22, 7: 0x23, 8: 0x17, 9: 0x24,
                          10: 0x25, 11: 0x26, 12: 0x32, 13: 0x31, 14: 0x18,
                          15: 0x19, 16: 0x10, 17: 0x13, 18: 0x1F, 19: 0x14,
                          20: 0x16, 21: 0x2F, 22: 0x11, 23: 0x2D,
                          24: 0x15, 25: 0x2C}[i]
_SCANCODES["space"] = 0x39

# Extended keys (E0 prefix): F11, F12
_EXTENDED_KEYS: frozenset[int] = frozenset({_SCANCODES["F11"], _SCANCODES["F12"]})

VALID_KEYS: frozenset[str] = frozenset(_SCANCODES.keys())


def is_admin() -> bool:
    """Check if current process is running with administrator privileges."""
    try:
        return ctypes.windll.shell32.IsUserAnAdmin() != 0
    except Exception:
        return False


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

_get_last_error = ctypes.windll.kernel32.GetLastError

_keybd_event = ctypes.windll.user32.keybd_event
_keybd_event.argtypes = (wintypes.BYTE, wintypes.BYTE, wintypes.DWORD, ctypes.c_ulong)
_keybd_event.restype = None

_send_message = ctypes.windll.user32.SendMessageW
_send_message.argtypes = (wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)
_send_message.restype = ctypes.c_longlong


def _make_send_input(vk: int, scancode: int, key_up: bool, extended: bool) -> _INPUT:
    inp = _INPUT()
    inp.type = INPUT_KEYBOARD
    if extended:
        # Extended keys (F11, F12) need scan code + E0 prefix
        inp.union.ki.wScan = scancode
        inp.union.ki.dwFlags = KEYEVENTF_SCANCODE | KEYEVENTF_EXTENDEDKEY
    else:
        # Normal keys use virtual key code; wScan MUST be 0 per MSDN
        inp.union.ki.wVk = vk
        inp.union.ki.wScan = 0
    if key_up:
        inp.union.ki.dwFlags |= KEYEVENTF_KEYUP
    return inp


def _make_lparam(scancode: int, key_up: bool, extended: bool) -> int:
    """Build lParam for WM_KEYDOWN/WM_KEYUP."""
    lp = (scancode & 0xFF) << 16
    if extended:
        lp |= 1 << 24
    if key_up:
        lp |= 1 << 31        # transition
        lp |= 1 << 30        # previous key state
    return lp


class KeySender:
    def __init__(self) -> None:
        self._admin_warned = False

    def is_valid_key(self, key_name: str) -> bool:
        return key_name in VALID_KEYS

    def resolve_key_name(self, key_name: str) -> str:
        return key_name

    def send(self, key_name: str, target_hwnd: int | None = None) -> None:
        """Send a keystroke using three strategies in parallel.

        Strategy 1: SendInput (VK codes, proper wScan=0)
        Strategy 2: keybd_event (older API, different kernel path)
        Strategy 3: SendMessage WM_KEYDOWN/WM_KEYUP (if HWND provided)

        Uses randomized hold duration (80–120ms) to appear more human-like.
        """
        if not self.is_valid_key(key_name):
            raise ValueError(f"不支持的按键: {key_name}")

        if not is_admin() and not self._admin_warned:
            logger.warning("工具未以管理员权限运行，游戏若以管理员运行则无法接收按键。")
            self._admin_warned = True

        vk = _VK_CODES[key_name]
        scancode = _SCANCODES[key_name]
        extended = scancode in _EXTENDED_KEYS

        # Strategy 1: SendInput
        down = _make_send_input(vk, scancode, key_up=False, extended=extended)
        up = _make_send_input(vk, scancode, key_up=True, extended=extended)
        inputs = (_INPUT * 2)(down, up)
        si_result = _send_input(2, inputs, ctypes.sizeof(_INPUT))
        if si_result == 0:
            err = _get_last_error()
            logger.error("SendInput 失败, GetLastError=%d", err)
        else:
            logger.info("按键发送: %s (SendInput=%d)", key_name, si_result)

        # Strategy 2: keybd_event (older API, may bypass SendInput hooks)
        kb_flags = KEYEVENTF_EXTENDEDKEY if extended else 0
        _keybd_event(vk, scancode, kb_flags, 0)
        time.sleep(random.uniform(0.04, 0.06))
        _keybd_event(vk, scancode, kb_flags | KEYEVENTF_KEYUP, 0)
        logger.info("按键发送: %s (keybd_event)", key_name)

        time.sleep(random.uniform(0.04, 0.06))

        # Strategy 3: SendMessage to target window (synchronous, bypasses hook chain)
        if target_hwnd and target_hwnd != 0:
            wparam = vk
            lparam_down = _make_lparam(scancode, key_up=False, extended=extended)
            lparam_up = _make_lparam(scancode, key_up=True, extended=extended)
            _send_message(target_hwnd, WM_KEYDOWN, wparam, lparam_down)
            time.sleep(random.uniform(0.03, 0.05))
            _send_message(target_hwnd, WM_KEYUP, wparam, lparam_up)
            logger.info("按键发送: %s (SendMessage to HWND=%d)", key_name, target_hwnd)
