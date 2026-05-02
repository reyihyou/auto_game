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
