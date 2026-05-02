from __future__ import annotations

import customtkinter as ctk

from src.config import Config, Rule
from src.controller import AutomationController, ControllerState
from src.gui.dialogs import ConfirmDialog, AddRuleDialog


class MainWindow(ctk.CTk):
    def __init__(
        self,
        config: Config,
        controller: AutomationController,
        on_close: object,
    ) -> None:
        super().__init__()
        self._config = config
        self._controller = controller
        self._on_close = on_close
        self._next_rule_id = max((r.id for r in config.rules), default=0) + 1

        self.title("梦幻西游助手")
        self.geometry("400x380")
        self.resizable(False, False)

        # Close button → minimize to tray
        self.protocol("WM_DELETE_WINDOW", self._on_close)

        self._build_ui()
        self._sync_rule_list()
        self._update_status(controller.state)

        controller.set_state_callback(self._on_state_changed)
        controller.set_confirm_callback(self._show_confirm_dialog)

    def _build_ui(self) -> None:
        # Top bar: title + status
        top = ctk.CTkFrame(self, fg_color="transparent")
        top.pack(fill="x", padx=16, pady=(12, 8))

        ctk.CTkLabel(
            top, text="梦幻西游助手", font=ctk.CTkFont(size=16, weight="bold")
        ).pack(side="left")

        self._status_label = ctk.CTkLabel(top, text="", font=ctk.CTkFont(size=12))
        self._status_label.pack(side="right")

        # Target window info
        info_frame = ctk.CTkFrame(self)
        info_frame.pack(fill="x", padx=16, pady=(0, 8))

        ctk.CTkLabel(info_frame, text="目标窗口：", font=ctk.CTkFont(size=12)).pack(
            side="left", padx=(10, 4), pady=8
        )
        ctk.CTkLabel(
            info_frame,
            text=self._config.target_window,
            font=ctk.CTkFont(size=12, weight="bold"),
        ).pack(side="left", pady=8)

        # Rule list
        self._rule_frame = ctk.CTkScrollableFrame(self, height=180)
        self._rule_frame.pack(fill="both", expand=True, padx=16, pady=(0, 8))

        # Add button
        ctk.CTkButton(
            self,
            text="+ 添加规则",
            width=120,
            command=self._show_add_rule_dialog,
        ).pack(pady=(0, 12))

    def _sync_rule_list(self) -> None:
        for w in self._rule_frame.winfo_children():
            w.destroy()
        if not self._config.rules:
            ctk.CTkLabel(
                self._rule_frame,
                text="暂无规则，点击下方按钮添加",
                text_color="gray",
            ).pack(pady=20)
            return
        for rule in self._config.rules:
            self._add_rule_row(rule)

    def _add_rule_row(self, rule: Rule) -> None:
        row = ctk.CTkFrame(self._rule_frame)
        row.pack(fill="x", padx=4, pady=2)

        ctk.CTkLabel(
            row, text=str(rule.id), width=24, font=ctk.CTkFont(size=12)
        ).pack(side="left", padx=4)

        ctk.CTkLabel(
            row, text=rule.key, font=ctk.CTkFont(size=13, weight="bold")
        ).pack(side="left", padx=4)

        ctk.CTkLabel(
            row, text=f"每 {rule.interval} 秒", text_color="gray", font=ctk.CTkFont(size=12)
        ).pack(side="left", padx=4)

        ctk.CTkButton(
            row,
            text="✕",
            width=28,
            height=28,
            fg_color="transparent",
            text_color="gray",
            hover_color="#fee2e2",
            command=lambda rid=rule.id: self._remove_rule(rid),
        ).pack(side="right", padx=4)

    def _show_add_rule_dialog(self) -> None:
        if len(self._config.rules) >= 3:
            return
        existing = {r.id for r in self._config.rules}
        AddRuleDialog(self, self._on_rule_added, existing)

    def _on_rule_added(self, key: str, interval: int) -> None:
        rule = Rule(id=self._next_rule_id, key=key, interval=interval)
        self._next_rule_id += 1
        self._config.add_rule(rule)
        self._sync_rule_list()
        self._controller._sync_rules()

    def _remove_rule(self, rule_id: int) -> None:
        self._config.remove_rule(rule_id)
        self._sync_rule_list()
        self._controller._sync_rules()

    def _on_state_changed(self, state: ControllerState) -> None:
        self.after(0, lambda: self._update_status(state))

    def _update_status(self, state: ControllerState) -> None:
        labels = {
            ControllerState.IDLE: ("空闲", "gray"),
            ControllerState.WAITING_CONF: ("等待确认", "#f59e0b"),
            ControllerState.RUNNING: ("运行中", "#22c55e"),
            ControllerState.PAUSED: ("已暂停", "#f59e0b"),
        }
        text, color = labels.get(state, ("未知", "gray"))
        self._status_label.configure(text=text, text_color=color)

    def _show_confirm_dialog(self) -> None:
        self.after(0, self._do_show_confirm)

    def _do_show_confirm(self) -> None:
        self.deiconify()
        self.lift()
        ConfirmDialog(
            self,
            on_confirm=self._controller.confirm,
            on_reject=self._controller.reject,
        )
