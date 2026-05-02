from __future__ import annotations

from pynput.keyboard import Key, KeyCode, Controller

VALID_KEYS: set[str] = set()

for n in range(1, 13):
    VALID_KEYS.add(f"f{n}")

for n in range(10):
    VALID_KEYS.add(str(n))

for c in range(ord("a"), ord("z") + 1):
    VALID_KEYS.add(chr(c))

VALID_KEYS.add("space")


class KeySender:
    def __init__(self) -> None:
        self._controller = Controller()

    def is_valid_key(self, key_name: str) -> bool:
        return key_name.lower() in VALID_KEYS

    def resolve_key_name(self, key_name: str) -> Key | KeyCode | str:
        name = key_name.lower()
        if name == "space":
            return Key.space
        if name.startswith("f") and len(name) <= 4:
            num = int(name[1:])
            if 1 <= num <= 12:
                return getattr(Key, name)
        if len(name) == 1 and name.isalnum():
            return KeyCode.from_char(name)
        return key_name

    def send(self, key_name: str) -> None:
        if not self.is_valid_key(key_name):
            raise ValueError(f"不支持的按键: {key_name}")
        key = self.resolve_key_name(key_name)
        self._controller.press(key)
        self._controller.release(key)
