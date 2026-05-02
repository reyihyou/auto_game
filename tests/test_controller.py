from __future__ import annotations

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
