"""System tray icon with the app menu."""
import threading
from typing import TYPE_CHECKING

import pystray
from PIL import Image, ImageDraw
from pystray import Menu, MenuItem as Item

import autostart
from i18n import t

if TYPE_CHECKING:
    from main import App


GOLD, DARK = (227, 180, 83, 255), (29, 28, 33, 255)


def make_icon(size: int = 64) -> Image.Image:
    """Gold tile with a dark magnifying glass over lines of text.

    Drawn at 1024px and scaled down, so edges stay smooth at every size.
    """
    s = 1024
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((16, 16, s - 16, s - 16), radius=200, fill=GOLD)

    cx, cy, r = 430, 430, 250  # lens centre and radius
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=DARK)
    for i, width in enumerate((300, 240, 280)):  # "text" inside the lens
        y = cy - 100 + i * 100
        d.rounded_rectangle((cx - width / 2, y - 22, cx + width / 2, y + 22), radius=22, fill=GOLD)

    # handle at 45° down-right, then the lens rim on top
    offset = 0.7071  # cos/sin of 45°
    start, end, handle = r + 21, r + 330, 120
    x0, y0, x1, y1 = cx + start * offset, cy + start * offset, cx + end * offset, cy + end * offset
    d.line((x0, y0, x1, y1), fill=DARK, width=handle)
    d.ellipse((x1 - handle / 2, y1 - handle / 2, x1 + handle / 2, y1 + handle / 2), fill=DARK)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=DARK, width=70)

    return img.resize((size, size), Image.LANCZOS)


class Tray:
    def __init__(self, app: "App"):
        self.app = app
        self.icon = pystray.Icon("LoreLens", make_icon(), "Lore Lens", menu=self._menu())

    def _menu(self) -> Menu:
        app = self.app
        return Menu(
            Item(lambda item: f"{t('explain_text')}  ({app.config['hotkey']})",
                 lambda icon, item: app.run_in_ui(app.start_capture), default=True),
            Item(lambda item: t("game_profile"), Menu(self._profile_items)),
            Item(lambda item: t("settings"), lambda icon, item: app.run_in_ui(app.open_settings)),
            Item(lambda item: t("autostart"), self._toggle_autostart, checked=lambda item: autostart.is_enabled()),
            Menu.SEPARATOR,
            Item(lambda item: t("quit"), lambda icon, item: app.run_in_ui(app.quit)),
        )

    def _profile_items(self):
        # pystray only accepts callbacks with 0-2 parameters, so bind the name via a factory
        def choose(name):
            return lambda icon, item: self.app.run_in_ui(self.app.set_profile, name)

        def is_active(name):
            return lambda item: self.app.config["active_profile"] == name

        for name in self.app.config["profiles"]:
            yield Item(name, choose(name), checked=is_active(name), radio=True)

    def _toggle_autostart(self, icon, item) -> None:
        try:
            autostart.set_enabled(not autostart.is_enabled())
        except OSError as e:
            self.notify(t("autostart_failed", error=e))
        icon.update_menu()

    def start(self, message: str) -> None:
        def setup(icon):
            icon.visible = True
            if message:
                icon.notify(message, "Lore Lens")
        threading.Thread(target=self.icon.run, kwargs={"setup": setup}, daemon=True).start()

    def notify(self, message: str) -> None:
        try:
            self.icon.notify(message, "Lore Lens")
        except Exception:  # noqa: BLE001 - notifications are optional
            pass

    def refresh(self) -> None:
        self.icon.update_menu()

    def stop(self) -> None:
        self.icon.stop()
