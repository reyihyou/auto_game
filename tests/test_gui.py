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
