from __future__ import annotations

import threading
from collections.abc import Callable
from pathlib import Path

from PIL import Image, ImageDraw


def create_default_icon(size: int = 64) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    margin = size // 8
    draw.rounded_rectangle(
        [margin, margin, size - margin, size - margin],
        radius=size // 6,
        fill=(58, 123, 213),
    )
    cx = size // 2
    cy = size // 2
    bar_w = size // 10
    gap = size // 10
    for offset in (-2, 0, 2):
        x = cx + offset * (bar_w + gap)
        draw.rounded_rectangle(
            [x - bar_w // 2, cy - size // 5, x + bar_w // 2, cy + size // 5],
            radius=bar_w // 3,
            fill="white",
        )
    return img


def ensure_icon(assets_dir: Path) -> Path:
    assets_dir.mkdir(parents=True, exist_ok=True)
    icon_path = assets_dir / "icon.png"
    if not icon_path.exists():
        img = create_default_icon()
        img.save(str(icon_path), "PNG")
    return icon_path


class TrayManager:
    def __init__(
        self,
        icon_path: Path,
        on_show: Callable[[], None],
        on_exit: Callable[[], None],
    ) -> None:
        self._icon_path = icon_path
        self._on_show = on_show
        self._on_exit = on_exit
        self._tray = None
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        import pystray

        self._tray = pystray.Icon(
            "mhxy_helper",
            Image.open(str(self._icon_path)),
            "梦幻西游助手",
            menu=pystray.Menu(
                pystray.MenuItem("显示主窗口", self._on_show, default=True),
                pystray.MenuItem("退出", self._on_exit),
            ),
        )
        self._thread = threading.Thread(target=self._tray.run, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        if self._tray:
            self._tray.stop()
