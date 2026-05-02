from __future__ import annotations

import threading
from collections.abc import Callable
from enum import Enum, auto

import win32gui


class WindowState(Enum):
    FOREGROUND = auto()
    BACKGROUND = auto()


class WindowMonitor:
    def __init__(
        self,
        target_window: str,
        poll_interval: float = 0.5,
    ) -> None:
        self.target_window = target_window
        self.poll_interval = poll_interval
        self._state: WindowState | None = None
        self._thread: threading.Thread | None = None
        self._on_change: Callable[[WindowState], None] | None = None
        self._stop_event = threading.Event()
        self._stop_event.set()

    @property
    def running(self) -> bool:
        return not self._stop_event.is_set()

    def set_callback(self, callback: Callable[[WindowState], None]) -> None:
        self._on_change = callback

    def _get_foreground_title(self) -> str:
        hwnd = win32gui.GetForegroundWindow()
        return win32gui.GetWindowText(hwnd)

    def get_foreground_hwnd(self) -> int:
        return win32gui.GetForegroundWindow()

    def _matches(self, title: str) -> bool:
        return bool(title) and self.target_window in title

    def _poll(self) -> None:
        current_state = self._state
        title = self._get_foreground_title()
        new_state = WindowState.FOREGROUND if self._matches(title) else WindowState.BACKGROUND
        if new_state != current_state:
            self._state = new_state
            if self._on_change:
                self._on_change(new_state)

    def _run_loop(self) -> None:
        while not self._stop_event.is_set():
            self._poll()
            self._stop_event.wait(self.poll_interval)

    def start(self) -> None:
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._run_loop, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=2.0)
