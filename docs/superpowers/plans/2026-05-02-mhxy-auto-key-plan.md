# 梦幻西游自动按键工具 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a Windows desktop automation tool that auto-presses configured keys at intervals when the 梦幻西游 window is in the foreground.

**Architecture:** Three-layer Python app — GUI (CustomTkinter + pystray), Controller (AutomationController state machine), Services (WindowMonitor, RuleEngine, KeySender). Threads communicate via queue.Queue + threading.Event; GUI callbacks via after().

**Tech Stack:** Python 3.11+, CustomTkinter, pystray, pywin32, pynput

---

### Task 1: Project scaffold and data models

**Files:**
- Create: `requirements.txt`
- Create: `pyproject.toml`
- Create: `src/__init__.py`
- Create: `src/config.py`
- Create: `tests/__init__.py`
- Create: `tests/test_config.py`

- [ ] **Step 1: Write requirements.txt**

```ini
customtkinter>=5.2.0
pystray>=0.19.0
pywin32>=306
pynput>=1.7.0
Pillow>=10.0.0
```

- [ ] **Step 2: Write pyproject.toml**

```toml
[project]
name = "mhxy-auto-key"
version = "1.0.0"
description = "梦幻西游自动按键工具"
requires-python = ">=3.11"

[project.scripts]
mhxy-auto-key = "src.main:main"
```

- [ ] **Step 3: Write the failing test for Rule model and config save/load**

```python
# tests/test_config.py
import json
import tempfile
from pathlib import Path
from src.config import Rule, Config, save_config, load_config


def test_rule_creation():
    rule = Rule(id=1, key="F5", interval=180)
    assert rule.id == 1
    assert rule.key == "F5"
    assert rule.interval == 180


def test_rule_to_dict():
    rule = Rule(id=1, key="F5", interval=180)
    d = rule.to_dict()
    assert d == {"id": 1, "key": "F5", "interval": 180}


def test_rule_from_dict():
    rule = Rule.from_dict({"id": 2, "key": "F6", "interval": 300})
    assert rule.id == 2
    assert rule.key == "F6"
    assert rule.interval == 300


def test_config_defaults():
    config = Config()
    assert config.target_window == "梦幻西游"
    assert config.rules == []


def test_config_add_rule():
    config = Config()
    rule = Rule(id=1, key="F5", interval=180)
    config.add_rule(rule)
    assert len(config.rules) == 1
    assert config.rules[0].key == "F5"


def test_config_add_rule_limit():
    config = Config()
    config.add_rule(Rule(id=1, key="F1", interval=10))
    config.add_rule(Rule(id=2, key="F2", interval=10))
    config.add_rule(Rule(id=3, key="F3", interval=10))
    try:
        config.add_rule(Rule(id=4, key="F4", interval=10))
        assert False, "should have raised"
    except ValueError:
        pass


def test_config_remove_rule():
    config = Config()
    rule = Rule(id=1, key="F5", interval=180)
    config.add_rule(rule)
    config.remove_rule(1)
    assert len(config.rules) == 0


def test_save_and_load_config():
    config = Config()
    config.add_rule(Rule(id=1, key="F5", interval=180))
    config.target_window = "测试窗口"

    with tempfile.TemporaryDirectory() as tmp:
        filepath = Path(tmp) / "config.json"
        save_config(config, filepath)
        loaded = load_config(filepath)
        assert loaded.target_window == "测试窗口"
        assert len(loaded.rules) == 1
        assert loaded.rules[0].key == "F5"
        assert loaded.rules[0].interval == 180


def test_load_config_missing_file_returns_default():
    config = load_config(Path("/nonexistent/config.json"))
    assert config.target_window == "梦幻西游"
    assert config.rules == []
```

- [ ] **Step 4: Run tests to verify they fail**

Run: `python -m pytest tests/test_config.py -v`
Expected: All tests FAIL — config module not found

- [ ] **Step 5: Write src/config.py**

```python
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional


@dataclass
class Rule:
    id: int
    key: str
    interval: int  # seconds

    def to_dict(self) -> dict:
        return {"id": self.id, "key": self.key, "interval": self.interval}

    @staticmethod
    def from_dict(d: dict) -> Rule:
        return Rule(id=d["id"], key=d["key"], interval=d["interval"])


@dataclass
class Config:
    target_window: str = "梦幻西游"
    rules: list[Rule] = field(default_factory=list)

    def add_rule(self, rule: Rule) -> None:
        if len(self.rules) >= 3:
            raise ValueError("最多只能添加 3 条规则")
        self.rules.append(rule)

    def remove_rule(self, rule_id: int) -> None:
        self.rules = [r for r in self.rules if r.id != rule_id]

    def to_dict(self) -> dict:
        return {
            "target_window": self.target_window,
            "rules": [r.to_dict() for r in self.rules],
        }

    @staticmethod
    def from_dict(d: dict) -> Config:
        config = Config(target_window=d.get("target_window", "梦幻西游"))
        for r in d.get("rules", []):
            config.rules.append(Rule.from_dict(r))
        return config


def save_config(config: Config, filepath: Path) -> None:
    filepath.parent.mkdir(parents=True, exist_ok=True)
    filepath.write_text(
        json.dumps(config.to_dict(), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def load_config(filepath: Path) -> Config:
    if not filepath.exists():
        return Config()
    try:
        data = json.loads(filepath.read_text(encoding="utf-8"))
        return Config.from_dict(data)
    except (json.JSONDecodeError, KeyError):
        return Config()
```

- [ ] **Step 6: Run tests to verify they pass**

Run: `python -m pytest tests/test_config.py -v`
Expected: All 9 tests PASS

- [ ] **Step 7: Commit**

```bash
git add requirements.txt pyproject.toml src/__init__.py src/config.py tests/__init__.py tests/test_config.py
git commit -m "feat: add project scaffold, config data models with save/load"
```

---

### Task 2: KeySender service

**Files:**
- Create: `src/key_sender.py`
- Create: `tests/test_key_sender.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/test_key_sender.py
from src.key_sender import KeySender, VALID_KEYS


def test_valid_keys_set():
    assert "F5" in VALID_KEYS
    assert "F12" in VALID_KEYS
    assert "a" in VALID_KEYS
    assert "z" in VALID_KEYS
    assert "1" in VALID_KEYS
    assert "9" in VALID_KEYS
    assert "space" in VALID_KEYS
    assert len(VALID_KEYS) > 20


def test_key_sender_init():
    ks = KeySender()
    assert ks is not None


def test_is_valid_key():
    ks = KeySender()
    assert ks.is_valid_key("F5") is True
    assert ks.is_valid_key("F99") is False
    assert ks.is_valid_key("") is False


def test_resolve_key_name():
    ks = KeySender()
    assert ks.resolve_key_name("F5").startswith("f5")
    assert ks.resolve_key_name("a") == "a"
    assert ks.resolve_key_name("space") == "space"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_key_sender.py -v`
Expected: FAIL — module not found

- [ ] **Step 3: Write src/key_sender.py**

```python
from __future__ import annotations

from pynput.keyboard import Key, KeyCode, Controller

VALID_KEYS: set[str] = set()

# F1–F12
for n in range(1, 13):
    VALID_KEYS.add(f"F{n}")

# 0–9
for n in range(10):
    VALID_KEYS.add(str(n))

# a–z
for c in range(ord("a"), ord("z") + 1):
    VALID_KEYS.add(chr(c))

# special
VALID_KEYS.add("space")


class KeySender:
    def __init__(self) -> None:
        self._controller = Controller()

    def is_valid_key(self, key_name: str) -> bool:
        return key_name.lower() in VALID_KEYS

    def resolve_key_name(self, key_name: str) -> Key | KeyCode | str:
        name = key_name.lower()
        if name == "space":
            return Key.space
        if name.startswith("f") and len(name) <= 4:
            num = int(name[1:])
            if 1 <= num <= 12:
                return getattr(Key, name)
        if len(name) == 1 and name.isalnum():
            return KeyCode.from_char(name)
        return key_name

    def send(self, key_name: str) -> None:
        if not self.is_valid_key(key_name):
            raise ValueError(f"不支持的按键: {key_name}")
        key = self.resolve_key_name(key_name)
        self._controller.press(key)
        self._controller.release(key)
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m pytest tests/test_key_sender.py -v`
Expected: All 4 tests PASS

- [ ] **Step 5: Commit**

```bash
git add src/key_sender.py tests/test_key_sender.py
git commit -m "feat: add KeySender service with pynput integration"
```

---

### Task 3: RuleEngine service

**Files:**
- Create: `src/rule_engine.py`
- Create: `tests/test_rule_engine.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/test_rule_engine.py
import time
from src.rule_engine import RuleEngine, RuleTimer
from src.config import Rule


def test_rule_timer_should_fire():
    rt = RuleTimer(Rule(id=1, key="F5", interval=1))
    assert rt.should_fire() is False
    time.sleep(0.6)
    assert rt.should_fire() is False
    time.sleep(0.6)
    assert rt.should_fire() is True
    # after firing, resets
    assert rt.should_fire() is False


def test_rule_timer_reset():
    rt = RuleTimer(Rule(id=1, key="F5", interval=10))
    time.sleep(0.3)
    rt.reset()
    rt.should_fire()  # consume
    time.sleep(0.3)
    assert rt.should_fire() is False


def test_rule_engine_add_rule():
    engine = RuleEngine()
    engine.add_rule(Rule(id=1, key="F5", interval=60))
    assert len(engine.rules) == 1


def test_rule_engine_remove_rule():
    engine = RuleEngine()
    engine.add_rule(Rule(id=1, key="F5", interval=60))
    engine.remove_rule(1)
    assert len(engine.rules) == 0


def test_rule_engine_get_due_rules():
    engine = RuleEngine()
    engine.add_rule(Rule(id=1, key="F5", interval=0))  # fires immediately
    due = engine.get_due_rules()
    assert len(due) == 1
    assert due[0].key == "F5"


def test_rule_engine_get_due_rules_none():
    engine = RuleEngine()
    engine.add_rule(Rule(id=1, key="F5", interval=99999))
    due = engine.get_due_rules()
    assert len(due) == 0


def test_rule_engine_sync_from_config():
    engine = RuleEngine()
    engine.sync_from_config_rules([
        Rule(id=1, key="F1", interval=10),
        Rule(id=2, key="F2", interval=20),
    ])
    assert len(engine.rules) == 2


def test_rule_engine_clear():
    engine = RuleEngine()
    engine.add_rule(Rule(id=1, key="F5", interval=60))
    engine.clear()
    assert len(engine.rules) == 0
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_rule_engine.py -v`
Expected: FAIL — module not found

- [ ] **Step 3: Write src/rule_engine.py**

```python
from __future__ import annotations

import time
from src.config import Rule


class RuleTimer:
    def __init__(self, rule: Rule) -> None:
        self.rule = rule
        self._last_fire: float = time.monotonic()

    def should_fire(self) -> bool:
        elapsed = time.monotonic() - self._last_fire
        if elapsed >= self.rule.interval:
            self._last_fire = time.monotonic()
            return True
        return False

    def reset(self) -> None:
        self._last_fire = time.monotonic()

    @property
    def remaining(self) -> float:
        elapsed = time.monotonic() - self._last_fire
        return max(0.0, self.rule.interval - elapsed)


class RuleEngine:
    def __init__(self) -> None:
        self._timers: dict[int, RuleTimer] = {}

    @property
    def rules(self) -> list[RuleTimer]:
        return list(self._timers.values())

    def add_rule(self, rule: Rule) -> None:
        self._timers[rule.id] = RuleTimer(rule)

    def remove_rule(self, rule_id: int) -> None:
        self._timers.pop(rule_id, None)

    def get_due_rules(self) -> list[Rule]:
        due: list[Rule] = []
        for rt in self._timers.values():
            if rt.should_fire():
                due.append(rt.rule)
        return due

    def sync_from_config_rules(self, rules: list[Rule]) -> None:
        existing_ids = set(self._timers.keys())
        new_ids = {r.id for r in rules}
        for rid in existing_ids - new_ids:
            del self._timers[rid]
        for rule in rules:
            if rule.id not in self._timers:
                self._timers[rule.id] = RuleTimer(rule)

    def clear(self) -> None:
        self._timers.clear()
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m pytest tests/test_rule_engine.py -v`
Expected: All 8 tests PASS

- [ ] **Step 5: Commit**

```bash
git add src/rule_engine.py tests/test_rule_engine.py
git commit -m "feat: add RuleEngine service with interval-based timer"
```

---

### Task 4: WindowMonitor service

**Files:**
- Create: `src/window_monitor.py`
- Create: `tests/test_window_monitor.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/test_window_monitor.py
from src.window_monitor import WindowMonitor


def test_window_monitor_init():
    wm = WindowMonitor(target_window="梦幻西游", poll_interval=0.1)
    assert wm.target_window == "梦幻西游"
    assert wm.poll_interval == 0.1
    assert wm.running is False


def test_window_monitor_default_poll_interval():
    wm = WindowMonitor(target_window="测试")
    assert wm.poll_interval == 0.5


def test_match_window_title():
    wm = WindowMonitor(target_window="梦幻西游")
    assert wm._matches("梦幻西游 ONLINE") is True
    assert wm._matches("梦幻西游 - 登录") is True
    assert wm._matches("魔兽世界") is False
    assert wm._matches("") is False
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_window_monitor.py -v`
Expected: FAIL — module not found

- [ ] **Step 3: Write src/window_monitor.py**

```python
from __future__ import annotations

import threading
import time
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
        self.running = False
        self._state: WindowState | None = None
        self._thread: threading.Thread | None = None
        self._on_change: Callable[[WindowState], None] | None = None

    def set_callback(self, callback: Callable[[WindowState], None]) -> None:
        self._on_change = callback

    def _get_foreground_title(self) -> str:
        hwnd = win32gui.GetForegroundWindow()
        return win32gui.GetWindowText(hwnd)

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
        while self.running:
            self._poll()
            time.sleep(self.poll_interval)

    def start(self) -> None:
        self.running = True
        self._thread = threading.Thread(target=self._run_loop, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self.running = False
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=2.0)
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m pytest tests/test_window_monitor.py -v`
Expected: All 4 tests PASS

- [ ] **Step 5: Commit**

```bash
git add src/window_monitor.py tests/test_window_monitor.py
git commit -m "feat: add WindowMonitor service for foreground window detection"
```

---

### Task 5: AutomationController state machine

**Files:**
- Create: `src/controller.py`
- Create: `tests/test_controller.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/test_controller.py
import time
import threading
from src.controller import AutomationController, ControllerState
from src.config import Config, Rule


def test_controller_initial_state():
    ctrl = AutomationController(Config())
    assert ctrl.state == ControllerState.IDLE


def test_controller_first_detection_triggers_confirm():
    ctrl = AutomationController(Config())
    ctrl._on_window_state_change(True)  # foreground
    assert ctrl.state == ControllerState.WAITING_CONF


def test_controller_confirm_starts_running():
    config = Config()
    config.add_rule(Rule(id=1, key="F5", interval=0))
    ctrl = AutomationController(config)
    ctrl._on_window_state_change(True)
    ctrl.confirm()
    assert ctrl.state == ControllerState.RUNNING


def test_controller_reject_returns_to_idle():
    ctrl = AutomationController(Config())
    ctrl._on_window_state_change(True)
    ctrl.reject()
    assert ctrl.state == ControllerState.IDLE


def test_controller_called_again_after_reject():
    """After reject, subsequent foreground detections do NOT re-prompt."""
    ctrl = AutomationController(Config())
    ctrl._on_window_state_change(True)
    ctrl.reject()
    ctrl._on_window_state_change(False)
    ctrl._on_window_state_change(True)
    assert ctrl.state == ControllerState.IDLE


def test_controller_pause_resume():
    config = Config()
    config.add_rule(Rule(id=1, key="F5", interval=0))
    ctrl = AutomationController(config)
    ctrl._on_window_state_change(True)
    ctrl.confirm()
    assert ctrl.state == ControllerState.RUNNING
    ctrl._on_window_state_change(False)
    assert ctrl.state == ControllerState.PAUSED
    ctrl._on_window_state_change(True)
    assert ctrl.state == ControllerState.RUNNING


def test_controller_stop():
    ctrl = AutomationController(Config())
    ctrl.start()
    assert ctrl._running is True
    ctrl.stop()
    assert ctrl._running is False
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_controller.py -v`
Expected: FAIL — module not found

- [ ] **Step 3: Write src/controller.py**

```python
from __future__ import annotations

import queue
import threading
import time
from collections.abc import Callable
from enum import Enum, auto

from src.config import Config, Rule
from src.rule_engine import RuleEngine
from src.key_sender import KeySender
from src.window_monitor import WindowMonitor, WindowState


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
                self._notify_state()
                if self._confirm_callback:
                    self._confirm_callback()
            elif self.state == ControllerState.PAUSED:
                self.state = ControllerState.RUNNING
                self._notify_state()
        else:
            if self.state == ControllerState.RUNNING:
                self.state = ControllerState.PAUSED
                self._notify_state()

    def confirm(self) -> None:
        if self.state == ControllerState.WAITING_CONF:
            self._confirmed = True
            self._sync_rules()
            self.state = ControllerState.RUNNING
            self._notify_state()

    def reject(self) -> None:
        if self.state == ControllerState.WAITING_CONF:
            self._confirmed = True  # mark so won't re-prompt
            self.state = ControllerState.IDLE
            self._notify_state()

    def _sync_rules(self) -> None:
        self._engine.sync_from_config_rules(self.config.rules)

    def _automation_loop(self) -> None:
        while self._running:
            self._process_queue()
            if self.state == ControllerState.RUNNING:
                for rule in self._engine.get_due_rules():
                    self._sender.send(rule.key)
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
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m pytest tests/test_controller.py -v`
Expected: All 7 tests PASS

- [ ] **Step 5: Commit**

```bash
git add src/controller.py tests/test_controller.py
git commit -m "feat: add AutomationController with state machine"
```

---

### Task 6: GUI — Confirm dialog and Add Rule dialog

**Files:**
- Create: `src/gui/__init__.py`
- Create: `src/gui/dialogs.py`
- Create: `tests/test_gui.py`

- [ ] **Step 1: Write the failing test for dialog data**

```python
# tests/test_gui.py
from src.gui.dialogs import get_available_keys


def test_get_available_keys():
    keys = get_available_keys()
    assert "F1" in keys
    assert "F12" in keys
    assert "1" in keys
    assert "9" in keys
    assert "a" in keys
    assert "z" in keys
    assert "space" in keys
    assert "F5" in keys
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_gui.py -v`
Expected: FAIL — module not found

- [ ] **Step 3: Write src/gui/dialogs.py**

```python
from __future__ import annotations

import customtkinter as ctk

from src.key_sender import VALID_KEYS


def get_available_keys() -> list[str]:
    keys = sorted(VALID_KEYS, key=_key_sort_order)
    return keys


def _key_sort_order(key: str) -> tuple[int, str]:
    if key.startswith("F"):
        try:
            return (0, f"{int(key[1:]):02d}")
        except ValueError:
            pass
    if key.isdigit():
        return (1, key)
    if key.isalpha():
        return (2, key)
    return (3, key)


class ConfirmDialog(ctk.CTkToplevel):
    def __init__(self, parent: ctk.CTk, on_confirm: object, on_reject: object) -> None:
        super().__init__(parent)
        self.title("检测到梦幻西游")
        self.geometry("320x160")
        self.resizable(False, False)
        self.grab_set()

        ctk.CTkLabel(
            self,
            text="梦幻西游窗口已在前台\n是否启动自动按键？",
            font=ctk.CTkFont(size=14),
        ).pack(pady=(24, 16))

        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack()

        ctk.CTkButton(
            btn_frame, text="开始执行", width=100, command=on_confirm
        ).pack(side="left", padx=8)

        ctk.CTkButton(
            btn_frame,
            text="暂不执行",
            width=100,
            fg_color="transparent",
            border_width=1,
            command=on_reject,
        ).pack(side="left", padx=8)


class AddRuleDialog(ctk.CTkToplevel):
    def __init__(
        self,
        parent: ctk.CTk,
        on_add: object,
        existing_ids: set[int],
    ) -> None:
        super().__init__(parent)
        self.title("添加规则")
        self.geometry("300x220")
        self.resizable(False, False)
        self.grab_set()

        ctk.CTkLabel(self, text="按键:", font=ctk.CTkFont(size=13)).pack(pady=(16, 4))
        self.key_var = ctk.StringVar(value="F5")
        keys = get_available_keys()
        self.key_menu = ctk.CTkOptionMenu(
            self, values=keys, variable=self.key_var
        )
        self.key_menu.pack()

        ctk.CTkLabel(self, text="间隔 (秒):", font=ctk.CTkFont(size=13)).pack(pady=(12, 4))
        self.interval_var = ctk.StringVar(value="180")
        self.interval_entry = ctk.CTkEntry(
            self, textvariable=self.interval_var, width=120
        )
        self.interval_entry.pack()

        self.error_label = ctk.CTkLabel(self, text="", text_color="red", font=ctk.CTkFont(size=11))
        self.error_label.pack(pady=(8, 0))

        self._on_add = on_add
        self._existing_ids = existing_ids

        ctk.CTkButton(self, text="添加", width=120, command=self._add).pack(pady=(12, 0))

    def _add(self) -> None:
        key = self.key_var.get()
        try:
            interval = int(self.interval_var.get())
        except ValueError:
            self.error_label.configure(text="间隔必须是一个整数")
            return
        if interval < 1 or interval > 9999:
            self.error_label.configure(text="间隔范围: 1–9999 秒")
            return
        self.error_label.configure(text="")
        self._on_add(key, interval)
        self.destroy()
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m pytest tests/test_gui.py -v`
Expected: 1 test PASS

- [ ] **Step 5: Commit**

```bash
git add src/gui/__init__.py src/gui/dialogs.py tests/test_gui.py
git commit -m "feat: add ConfirmDialog and AddRuleDialog for GUI"
```

---

### Task 7: GUI — Main window

**Files:**
- Create: `src/gui/main_window.py`

- [ ] **Step 1: Write src/gui/main_window.py**

```python
from __future__ import annotations

import customtkinter as ctk

from src.config import Config, Rule
from src.controller import AutomationController, ControllerState
from src.gui.dialogs import ConfirmDialog, AddRuleDialog


class MainWindow(ctk.CTk):
    def __init__(
        self,
        config: Config,
        controller: AutomationController,
        on_close: object,
    ) -> None:
        super().__init__()
        self._config = config
        self._controller = controller
        self._on_close = on_close
        self._next_rule_id = max((r.id for r in config.rules), default=0) + 1

        self.title("梦幻西游助手")
        self.geometry("400x380")
        self.resizable(False, False)

        # Close button → minimize to tray
        self.protocol("WM_DELETE_WINDOW", self._on_close)

        self._build_ui()
        self._sync_rule_list()
        self._update_status(controller.state)

        controller.set_state_callback(self._on_state_changed)
        controller.set_confirm_callback(self._show_confirm_dialog)

    def _build_ui(self) -> None:
        # Top bar: title + status
        top = ctk.CTkFrame(self, fg_color="transparent")
        top.pack(fill="x", padx=16, pady=(12, 8))

        ctk.CTkLabel(
            top, text="梦幻西游助手", font=ctk.CTkFont(size=16, weight="bold")
        ).pack(side="left")

        self._status_label = ctk.CTkLabel(top, text="", font=ctk.CTkFont(size=12))
        self._status_label.pack(side="right")

        # Target window info
        info_frame = ctk.CTkFrame(self)
        info_frame.pack(fill="x", padx=16, pady=(0, 8))

        ctk.CTkLabel(info_frame, text="目标窗口：", font=ctk.CTkFont(size=12)).pack(
            side="left", padx=(10, 4), pady=8
        )
        ctk.CTkLabel(
            info_frame,
            text=self._config.target_window,
            font=ctk.CTkFont(size=12, weight="bold"),
        ).pack(side="left", pady=8)

        # Rule list
        self._rule_frame = ctk.CTkScrollableFrame(self, height=180)
        self._rule_frame.pack(fill="both", expand=True, padx=16, pady=(0, 8))

        # Add button
        ctk.CTkButton(
            self,
            text="+ 添加规则",
            width=120,
            command=self._show_add_rule_dialog,
        ).pack(pady=(0, 12))

    def _sync_rule_list(self) -> None:
        for w in self._rule_frame.winfo_children():
            w.destroy()
        if not self._config.rules:
            ctk.CTkLabel(
                self._rule_frame,
                text="暂无规则，点击下方按钮添加",
                text_color="gray",
            ).pack(pady=20)
            return
        for rule in self._config.rules:
            self._add_rule_row(rule)

    def _add_rule_row(self, rule: Rule) -> None:
        row = ctk.CTkFrame(self._rule_frame)
        row.pack(fill="x", padx=4, pady=2)

        ctk.CTkLabel(
            row, text=str(rule.id), width=24, font=ctk.CTkFont(size=12)
        ).pack(side="left", padx=4)

        ctk.CTkLabel(
            row, text=rule.key, font=ctk.CTkFont(size=13, weight="bold")
        ).pack(side="left", padx=4)

        ctk.CTkLabel(
            row, text=f"每 {rule.interval} 秒", text_color="gray", font=ctk.CTkFont(size=12)
        ).pack(side="left", padx=4)

        ctk.CTkButton(
            row,
            text="✕",
            width=28,
            height=28,
            fg_color="transparent",
            text_color="gray",
            hover_color="#fee2e2",
            command=lambda rid=rule.id: self._remove_rule(rid),
        ).pack(side="right", padx=4)

    def _show_add_rule_dialog(self) -> None:
        if len(self._config.rules) >= 3:
            return
        existing = {r.id for r in self._config.rules}
        AddRuleDialog(self, self._on_rule_added, existing)

    def _on_rule_added(self, key: str, interval: int) -> None:
        rule = Rule(id=self._next_rule_id, key=key, interval=interval)
        self._next_rule_id += 1
        self._config.add_rule(rule)
        self._sync_rule_list()
        self._controller._sync_rules()

    def _remove_rule(self, rule_id: int) -> None:
        self._config.remove_rule(rule_id)
        self._sync_rule_list()
        self._controller._sync_rules()

    def _on_state_changed(self, state: ControllerState) -> None:
        self.after(0, lambda: self._update_status(state))

    def _update_status(self, state: ControllerState) -> None:
        labels = {
            ControllerState.IDLE: ("空闲", "gray"),
            ControllerState.WAITING_CONF: ("等待确认", "#f59e0b"),
            ControllerState.RUNNING: ("运行中", "#22c55e"),
            ControllerState.PAUSED: ("已暂停", "#f59e0b"),
        }
        text, color = labels.get(state, ("未知", "gray"))
        self._status_label.configure(text=text, text_color=color)

    def _show_confirm_dialog(self) -> None:
        self.after(0, self._do_show_confirm)

    def _do_show_confirm(self) -> None:
        self.deiconify()
        self.lift()
        ConfirmDialog(
            self,
            on_confirm=self._controller.confirm,
            on_reject=self._controller.reject,
        )
```

- [ ] **Step 2: Commit**

```bash
git add src/gui/main_window.py
git commit -m "feat: add MainWindow with rule list, status display, add/remove rules"
```

---

### Task 8: System tray integration

**Files:**
- Create: `src/gui/tray.py`
- Create: `assets/icon.png` (generate programmatically)

- [ ] **Step 1: Write src/gui/tray.py**

```python
from __future__ import annotations

import threading
from collections.abc import Callable
from pathlib import Path

from PIL import Image, ImageDraw


def create_default_icon(size: int = 64) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    margin = size // 8
    draw.rounded_rectangle(
        [margin, margin, size - margin, size - margin],
        radius=size // 6,
        fill=(58, 123, 213),
    )
    cx = size // 2
    cy = size // 2
    bar_w = size // 10
    gap = size // 10
    for offset in (-2, 0, 2):
        x = cx + offset * (bar_w + gap)
        draw.rounded_rectangle(
            [x - bar_w // 2, cy - size // 5, x + bar_w // 2, cy + size // 5],
            radius=bar_w // 3,
            fill="white",
        )
    return img


def ensure_icon(assets_dir: Path) -> Path:
    assets_dir.mkdir(parents=True, exist_ok=True)
    icon_path = assets_dir / "icon.png"
    if not icon_path.exists():
        img = create_default_icon()
        img.save(str(icon_path), "PNG")
    return icon_path


class TrayManager:
    def __init__(
        self,
        icon_path: Path,
        on_show: Callable[[], None],
        on_exit: Callable[[], None],
    ) -> None:
        self._icon_path = icon_path
        self._on_show = on_show
        self._on_exit = on_exit
        self._tray = None
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        import pystray

        self._tray = pystray.Icon(
            "mhxy_helper",
            Image.open(str(self._icon_path)),
            "梦幻西游助手",
            menu=pystray.Menu(
                pystray.MenuItem("显示主窗口", self._on_show, default=True),
                pystray.MenuItem("退出", self._on_exit),
            ),
        )
        self._thread = threading.Thread(target=self._tray.run, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        if self._tray:
            self._tray.stop()
```

- [ ] **Step 2: Commit**

```bash
git add src/gui/tray.py
git commit -m "feat: add system tray integration with pystray"
```

---

### Task 9: Entry point — wire everything together

**Files:**
- Create: `src/main.py`

- [ ] **Step 1: Write src/main.py**

```python
from __future__ import annotations

import sys
from pathlib import Path

from src.config import Config, load_config, save_config
from src.controller import AutomationController
from src.gui.main_window import MainWindow
from src.gui.tray import TrayManager, ensure_icon


CONFIG_PATH = Path(__file__).resolve().parent.parent / "config.json"
ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"


def main() -> None:
    config = load_config(CONFIG_PATH)
    controller = AutomationController(config)

    app_guard = {"exiting": False}

    def on_window_close() -> None:
        app.withdraw()

    def on_tray_show() -> None:
        app.deiconify()
        app.lift()

    def on_tray_exit() -> None:
        app_guard["exiting"] = True
        controller.stop()
        save_config(config, CONFIG_PATH)
        tray.stop()
        app.destroy()
        sys.exit(0)

    app = MainWindow(config=config, controller=controller, on_close=on_window_close)

    icon_path = ensure_icon(ASSETS_DIR)
    tray = TrayManager(
        icon_path=icon_path,
        on_show=on_tray_show,
        on_exit=on_tray_exit,
    )
    tray.start()

    controller.start()

    app.mainloop()


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Smoke test — verify the app launches without crashing**

Run: `python -m src.main` (manually verify window appears, then close)

- [ ] **Step 3: Commit**

```bash
git add src/main.py
git commit -m "feat: add entry point wiring GUI, controller, and tray together"
```

---

### Task 10: PyInstaller build configuration

**Files:**
- Create: `build.spec`

- [ ] **Step 1: Write build.spec**

```python
# PyInstaller spec for 梦幻西游自动按键工具
# Build: pyinstaller build.spec

a = Analysis(
    ['src/main.py'],
    pathex=[],
    binaries=[],
    datas=[
        ('assets/icon.png', 'assets'),
        ('config.json', '.'),
    ],
    hiddenimports=[
        'pystray._win32',
        'pystray._util',
        'PIL._imagingft',
        'win32gui',
        'win32api',
        'pynput.keyboard._win32',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='mhxy-auto-key',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_tracked=False,
    argv_emulation=False,
    target_arch=None,
    icon='assets/icon.png',
)
```

- [ ] **Step 2: Verify build spec is valid**

Run: `pyi-archive_viewer --check build.spec` (optional, for verification)

- [ ] **Step 3: Commit**

```bash
git add build.spec
git commit -m "build: add PyInstaller spec for single-exe packaging"
```

---
