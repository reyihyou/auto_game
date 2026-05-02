import time
from src.rule_engine import RuleEngine, RuleTimer
from src.config import Rule


def test_rule_timer_try_fire():
    rt = RuleTimer(Rule(id=1, key="F5", interval=1))
    assert rt.try_fire() is False
    time.sleep(0.6)
    assert rt.try_fire() is False
    time.sleep(0.6)
    assert rt.try_fire() is True
    # after firing, resets
    assert rt.try_fire() is False


def test_rule_timer_reset():
    rt = RuleTimer(Rule(id=1, key="F5", interval=0.5))
    time.sleep(0.3)
    rt.reset()
    time.sleep(0.3)
    assert rt.try_fire() is False
    time.sleep(0.3)
    assert rt.try_fire() is True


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


def test_rule_timer_remaining():
    rt = RuleTimer(Rule(id=1, key="F5", interval=10))
    assert 0 <= rt.remaining <= 10
    time.sleep(0.5)
    assert rt.remaining < 10


def test_rule_engine_sync_from_config_removes_stale():
    engine = RuleEngine()
    engine.add_rule(Rule(id=1, key="F1", interval=10))
    engine.add_rule(Rule(id=2, key="F2", interval=20))
    engine.sync_from_config_rules([Rule(id=1, key="F1", interval=10)])
    assert len(engine.rules) == 1


def test_rule_engine_clear():
    engine = RuleEngine()
    engine.add_rule(Rule(id=1, key="F5", interval=60))
    engine.clear()
    assert len(engine.rules) == 0
