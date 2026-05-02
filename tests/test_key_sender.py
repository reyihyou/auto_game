from unittest.mock import patch

import pytest
from pynput.keyboard import Key, KeyCode

from src.key_sender import KeySender, VALID_KEYS, _to_pynput_key


def test_valid_keys_set():
    assert "f5" in VALID_KEYS
    assert "f12" in VALID_KEYS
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


def test_to_pynput_key_space():
    result = _to_pynput_key("space")
    assert result == Key.space


def test_to_pynput_key_function():
    result = _to_pynput_key("f5")
    assert result == Key.f5


def test_to_pynput_key_char():
    result = _to_pynput_key("a")
    assert isinstance(result, KeyCode)
    assert result.char == "a"


def test_to_pynput_key_unknown():
    result = _to_pynput_key("unknown")
    assert result == "unknown"


def test_send_raises_on_invalid_key():
    ks = KeySender()
    with pytest.raises(ValueError, match="不支持的按键"):
        ks.send("F99")


def test_send_presses_and_releases_valid_key():
    ks = KeySender()
    with patch.object(ks._controller, "press") as mock_press, \
         patch.object(ks._controller, "release") as mock_release:
        ks.send("F5")
        mock_press.assert_called_once()
        mock_release.assert_called_once()
