# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

梦幻西游自动按键工具 — a Windows desktop automation tool that auto-presses configured keys at intervals when the 梦幻西游 game window is in the foreground. Supports system tray operation with up to 3 concurrent automation rules.

## Commands

```bash
# Run all tests
python -m pytest -v

# Run a single test file
python -m pytest tests/test_rule_engine.py -v

# Run a single test
python -m pytest tests/test_config.py::test_save_and_load_config -v

# Install dependencies
pip install -r requirements.txt

# Build standalone exe
pyinstaller build.spec
```

## Architecture

Three-layer architecture: **GUI → Controller → Services**

```
src/gui/          # GUI layer (CustomTkinter + pystray)
  main_window.py  — Main window with rule list, status display
  dialogs.py      — ConfirmDialog + AddRuleDialog
  tray.py         — System tray icon and menu
src/controller.py  # AutomationController — state machine coordinator
src/              # Services layer (no GUI dependencies)
  config.py       — Rule/Config data models, JSON save/load
  rule_engine.py  — RuleTimer + RuleEngine, interval-based scheduling
  key_sender.py   — KeySender wraps pynput Controller
  window_monitor.py — WindowMonitor polls foreground window via win32gui
```

**Thread model:** Main thread (GUI) + WindowMonitor daemon thread (polling) + automation daemon thread (rule dispatch). Thread-safe communication via `queue.Queue`; GUI callbacks dispatched with `after(0, ...)`.

**State machine:** IDLE → WAITING_CONF → RUNNING ⇄ PAUSED. User confirms on first detection; subsequent foreground/background changes pause/resume automatically without re-prompting.

## Key Dependencies

customtkinter, pystray, pywin32, pynput, Pillow. See `requirements.txt`.
