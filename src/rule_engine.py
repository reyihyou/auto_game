from __future__ import annotations

import logging
import time
from src.config import Rule

logger = logging.getLogger(__name__)


class RuleTimer:
    def __init__(self, rule: Rule) -> None:
        self.rule = rule
        self._last_fire: float = time.monotonic()

    def try_fire(self) -> bool:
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
            if rt.try_fire():
                logger.info("倒计时触发: 按键=%s, 间隔=%ds", rt.rule.key, rt.rule.interval)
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
            else:
                self._timers[rule.id].rule = rule
                self._timers[rule.id].reset()

    def clear(self) -> None:
        self._timers.clear()
