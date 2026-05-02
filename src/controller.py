from __future__ import annotations

import logging
import queue
import threading
import time
from collections.abc import Callable
from enum import Enum, auto

from src.config import Config
from src.rule_engine import RuleEngine
from src.key_sender import KeySender
from src.window_monitor import WindowMonitor, WindowState

logger = logging.getLogger(__name__)


class ControllerState(Enum):
    IDLE = auto()
    WAITING_CONF = auto()
    RUNNING = auto()
    PAUSED = auto()


class AutomationController:
    def __init__(self, config: Config) -> None:
        self.config = config
        self.state = ControllerState.IDLE
        self._running = False
        self._confirmed = False
        self._thread: threading.Thread | None = None
        self._monitor: WindowMonitor | None = None
        self._engine = RuleEngine()
        self._sender = KeySender()
        self._state_callbacks: list[Callable[[ControllerState], None]] = []
        self._confirm_callback: Callable[[], None] | None = None
        self._queue: queue.Queue[bool] = queue.Queue()
        self._last_error: str = ""

    def set_state_callback(self, cb: Callable[[ControllerState], None]) -> None:
        self._state_callbacks.append(cb)

    def set_confirm_callback(self, cb: Callable[[], None]) -> None:
        self._confirm_callback = cb

    def _notify_state(self) -> None:
        for cb in self._state_callbacks:
            cb(self.state)

    def _on_window_state_change(self, is_foreground: bool) -> None:
        self._queue.put(is_foreground)

    def _process_queue(self) -> None:
        try:
            while True:
                is_foreground = self._queue.get_nowait()
                self._handle(is_foreground)
        except queue.Empty:
            pass

    def _handle(self, is_foreground: bool) -> None:
        if is_foreground:
            if self.state == ControllerState.IDLE and not self._confirmed:
                self.state = ControllerState.WAITING_CONF
                logger.info("检测到目标窗口，等待用户确认")
                self._notify_state()
                if self._confirm_callback:
                    self._confirm_callback()
            elif self.state == ControllerState.PAUSED:
                self.state = ControllerState.RUNNING
                logger.info("目标窗口回到前台，恢复自动按键")
                self._notify_state()
        else:
            if self.state == ControllerState.RUNNING:
                self.state = ControllerState.PAUSED
                logger.info("目标窗口失去焦点，暂停自动按键")
                self._notify_state()

    def confirm(self) -> None:
        if self.state == ControllerState.WAITING_CONF:
            self._confirmed = True
            self._sync_rules()
            self.state = ControllerState.RUNNING
            logger.info("用户确认，开始自动按键")
            self._notify_state()

    def reject(self) -> None:
        if self.state == ControllerState.WAITING_CONF:
            self._confirmed = True
            self.state = ControllerState.IDLE
            self._notify_state()

    def _sync_rules(self) -> None:
        self._engine.sync_from_config_rules(self.config.rules)

    def _automation_loop(self) -> None:
        while self._running:
            try:
                self._process_queue()
                if self.state == ControllerState.RUNNING:
                    hwnd = self._monitor.get_foreground_hwnd() if self._monitor else 0
                    for rule in self._engine.get_due_rules():
                        self._sender.send(rule.key, target_hwnd=hwnd)
            except Exception as e:
                self._last_error = str(e)
                logger.error("自动化循环异常: %s", e)
            time.sleep(0.2)

    def start(self) -> None:
        self._running = True
        self._sync_rules()
        self._monitor = WindowMonitor(target_window=self.config.target_window)
        self._monitor.set_callback(
            lambda ws: self._on_window_state_change(ws == WindowState.FOREGROUND)
        )
        self._monitor.start()
        self._thread = threading.Thread(target=self._automation_loop, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._running = False
        if self._monitor:
            self._monitor.stop()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=3.0)
