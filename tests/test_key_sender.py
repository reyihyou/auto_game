from unittest.mock import patch

import pytest

from src.key_sender import KeySender, VALID_KEYS, is_admin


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
    assert ks.resolve_key_name("F5") == "F5"
    assert ks.resolve_key_name("a") == "a"
    assert ks.resolve_key_name("space") == "space"


def test_send_raises_on_invalid_key():
    ks = KeySender()
    with pytest.raises(ValueError, match="不支持的按键"):
        ks.send("F99")


def test_send_valid_key():
    ks = KeySender()
    with patch("src.key_sender.is_admin", return_value=True), \
         patch("src.key_sender._send_input", return_value=2) as mock_si, \
         patch("src.key_sender._keybd_event"), \
         patch("src.key_sender._send_message"):
        ks.send("F5")
        assert mock_si.call_count == 1


def test_send_with_hwnd():
    ks = KeySender()
    with patch("src.key_sender.is_admin", return_value=True), \
         patch("src.key_sender._send_input", return_value=2) as mock_si, \
         patch("src.key_sender._keybd_event"), \
         patch("src.key_sender._send_message") as mock_sm:
        ks.send("F5", target_hwnd=12345)
        assert mock_si.call_count == 1
        assert mock_sm.call_count == 2  # WM_KEYDOWN + WM_KEYUP


def test_is_admin():
    result = is_admin()
    assert isinstance(result, bool)
