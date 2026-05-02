from __future__ import annotations

import customtkinter as ctk

from src.key_sender import VALID_KEYS


def get_available_keys() -> list[str]:
    keys = sorted(VALID_KEYS, key=_key_sort_order)
    return [_normalize_key(k) for k in keys]


def _normalize_key(key: str) -> str:
    if key.startswith("f") and len(key) > 1 and key[1:].isdigit():
        return "F" + key[1:]
    return key


def _key_sort_order(key: str) -> tuple[int, str]:
    normalized = _normalize_key(key)
    if normalized.startswith("F"):
        try:
            return (0, f"{int(normalized[1:]):02d}")
        except ValueError:
            pass
    if normalized.isdigit():
        return (1, normalized)
    if normalized.isalpha():
        return (2, normalized)
    return (3, normalized)


class ConfirmDialog(ctk.CTkToplevel):
    def __init__(self, parent: ctk.CTk, on_confirm: object, on_reject: object) -> None:
        super().__init__(parent)
        self.title("检测到梦幻西游")
        self.geometry("320x160")
        self.resizable(False, False)
        self.grab_set()

        ctk.CTkLabel(
            self,
            text="梦幻西游窗口已在前台\n是否启动自动按键？",
            font=ctk.CTkFont(size=14),
        ).pack(pady=(24, 16))

        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack()

        ctk.CTkButton(
            btn_frame, text="开始执行", width=100, command=on_confirm
        ).pack(side="left", padx=8)

        ctk.CTkButton(
            btn_frame,
            text="暂不执行",
            width=100,
            fg_color="transparent",
            border_width=1,
            command=on_reject,
        ).pack(side="left", padx=8)


class AddRuleDialog(ctk.CTkToplevel):
    def __init__(
        self,
        parent: ctk.CTk,
        on_add: object,
        existing_ids: set[int],
    ) -> None:
        super().__init__(parent)
        self.title("添加规则")
        self.geometry("300x220")
        self.resizable(False, False)
        self.grab_set()

        ctk.CTkLabel(self, text="按键:", font=ctk.CTkFont(size=13)).pack(pady=(16, 4))
        self.key_var = ctk.StringVar(value="F5")
        keys = get_available_keys()
        self.key_menu = ctk.CTkOptionMenu(
            self, values=keys, variable=self.key_var
        )
        self.key_menu.pack()

        ctk.CTkLabel(self, text="间隔 (秒):", font=ctk.CTkFont(size=13)).pack(pady=(12, 4))
        self.interval_var = ctk.StringVar(value="180")
        self.interval_entry = ctk.CTkEntry(
            self, textvariable=self.interval_var, width=120
        )
        self.interval_entry.pack()

        self.error_label = ctk.CTkLabel(self, text="", text_color="red", font=ctk.CTkFont(size=11))
        self.error_label.pack(pady=(8, 0))

        self._on_add = on_add
        self._existing_ids = existing_ids

        ctk.CTkButton(self, text="添加", width=120, command=self._add).pack(pady=(12, 0))

    def _add(self) -> None:
        key = self.key_var.get()
        try:
            interval = int(self.interval_var.get())
        except ValueError:
            self.error_label.configure(text="间隔必须是一个整数")
            return
        if interval < 1 or interval > 9999:
            self.error_label.configure(text="间隔范围: 1–9999 秒")
            return
        self.error_label.configure(text="")
        self._on_add(key, interval)
        self.destroy()
