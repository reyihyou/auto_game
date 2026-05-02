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
