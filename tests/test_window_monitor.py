from unittest.mock import patch
from src.window_monitor import WindowMonitor, WindowState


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


def test_poll_detects_foreground_and_fires_callback():
    wm = WindowMonitor(target_window="梦幻西游")
    calls = []
    wm.set_callback(lambda s: calls.append(s))
    with patch.object(wm, '_get_foreground_title', return_value="梦幻西游 ONLINE"):
        wm._poll()
    assert wm._state == WindowState.FOREGROUND
    assert calls == [WindowState.FOREGROUND]


def test_poll_detects_background():
    wm = WindowMonitor(target_window="梦幻西游")
    wm._state = WindowState.FOREGROUND
    calls = []
    wm.set_callback(lambda s: calls.append(s))
    with patch.object(wm, '_get_foreground_title', return_value="Chrome"):
        wm._poll()
    assert wm._state == WindowState.BACKGROUND
    assert calls == [WindowState.BACKGROUND]


def test_poll_no_callback_when_no_change():
    wm = WindowMonitor(target_window="梦幻西游")
    wm._state = WindowState.FOREGROUND
    calls = []
    wm.set_callback(lambda s: calls.append(s))
    with patch.object(wm, '_get_foreground_title', return_value="梦幻西游 ONLINE"):
        wm._poll()
    assert calls == []  # state didn't change, so no callback


def test_start_clears_stop_event_and_starts_thread():
    wm = WindowMonitor(target_window="梦幻西游")
    assert wm.running is False
    wm.start()
    assert wm.running is True
    assert wm._thread is not None
    assert wm._thread.is_alive()
    wm.stop()


def test_stop_sets_event_and_waits_for_thread():
    wm = WindowMonitor(target_window="梦幻西游")
    wm.start()
    wm.stop()
    assert wm.running is False
    assert not wm._thread.is_alive()


def test_running_property_tracks_event_state():
    wm = WindowMonitor(target_window="梦幻西游")
    assert wm.running is False
    wm._stop_event.clear()
    assert wm.running is True
    wm._stop_event.set()
    assert wm.running is False


def test_get_foreground_title():
    wm = WindowMonitor(target_window="梦幻西游")
    with patch("src.window_monitor.win32gui.GetForegroundWindow", return_value=123):
        with patch("src.window_monitor.win32gui.GetWindowText", return_value="梦幻西游 ONLINE"):
            title = wm._get_foreground_title()
    assert title == "梦幻西游 ONLINE"


def test_run_loop_polls_until_stopped():
    wm = WindowMonitor(target_window="梦幻西游", poll_interval=0.01)
    poll_count = 0
    original_poll = wm._poll

    def counting_poll():
        nonlocal poll_count
        poll_count += 1
        if poll_count >= 3:
            wm._stop_event.set()

    wm._poll = counting_poll
    wm._stop_event.clear()
    wm._run_loop()
    assert poll_count >= 3
    assert wm.running is False
