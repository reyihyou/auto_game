from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional


@dataclass
class Rule:
    id: int
    key: str
    interval: int  # seconds

    def to_dict(self) -> dict:
        return {"id": self.id, "key": self.key, "interval": self.interval}

    @staticmethod
    def from_dict(d: dict) -> Rule:
        return Rule(id=d["id"], key=d["key"], interval=d["interval"])


@dataclass
class Config:
    target_window: str = "梦幻西游"
    rules: list[Rule] = field(default_factory=list)

    def add_rule(self, rule: Rule) -> None:
        if len(self.rules) >= 3:
            raise ValueError("最多只能添加 3 条规则")
        self.rules.append(rule)

    def remove_rule(self, rule_id: int) -> None:
        self.rules = [r for r in self.rules if r.id != rule_id]

    def to_dict(self) -> dict:
        return {
            "target_window": self.target_window,
            "rules": [r.to_dict() for r in self.rules],
        }

    @staticmethod
    def from_dict(d: dict) -> Config:
        config = Config(target_window=d.get("target_window", "梦幻西游"))
        for r in d.get("rules", []):
            config.rules.append(Rule.from_dict(r))
        return config


def save_config(config: Config, filepath: Path) -> None:
    filepath.parent.mkdir(parents=True, exist_ok=True)
    filepath.write_text(
        json.dumps(config.to_dict(), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def load_config(filepath: Path) -> Config:
    if not filepath.exists():
        return Config()
    try:
        data = json.loads(filepath.read_text(encoding="utf-8"))
        return Config.from_dict(data)
    except (json.JSONDecodeError, KeyError):
        return Config()
