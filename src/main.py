from __future__ import annotations

import logging
import sys
from pathlib import Path

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(message)s",
    datefmt="%H:%M:%S",
    stream=sys.stdout,
)

from src.config import Config, load_config, save_config
from src.controller import AutomationController
from src.gui.main_window import MainWindow
from src.gui.tray import TrayManager, ensure_icon


CONFIG_PATH = Path(__file__).resolve().parent.parent / "config.json"
ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"


def main() -> None:
    config = load_config(CONFIG_PATH)
    controller = AutomationController(config)

    app_guard = {"exiting": False}

    def on_window_close() -> None:
        app.withdraw()

    def on_tray_show() -> None:
        app.deiconify()
        app.lift()

    def on_tray_exit() -> None:
        app_guard["exiting"] = True
        controller.stop()
        save_config(config, CONFIG_PATH)
        tray.stop()
        app.destroy()
        sys.exit(0)

    app = MainWindow(config=config, controller=controller, on_close=on_window_close)

    icon_path = ensure_icon(ASSETS_DIR)
    tray = TrayManager(
        icon_path=icon_path,
        on_show=on_tray_show,
        on_exit=on_tray_exit,
    )
    tray.start()

    controller.start()

    app.mainloop()


if __name__ == "__main__":
    main()
