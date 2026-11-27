"""System tray icon with the app menu."""
import threading
from typing import TYPE_CHECKING

import pystray
from PIL import Image, ImageDraw, ImageFont
from pystray import Menu, MenuItem as Item

import autostart
from i18n import t

if TYPE_CHECKING:
    from main import App


def make_icon(size: int = 64) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((2, 2, size - 2, size - 2), radius=size // 5, fill=(227, 180, 83, 255))
    try:
        font = ImageFont.truetype("georgiab.ttf", int(size * 0.62))
    except OSError:
        font = ImageFont.load_default()
    d.text((size / 2, size / 2 + 2), "?", fill=(29, 28, 33, 255), font=font, anchor="mm")
    return img


class Tray:
    def __init__(self, app: "App"):
        self.app = app
        self.icon = pystray.Icon("WordExplainer", make_icon(), "Word Explainer", menu=self._menu())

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
                icon.notify(message, "Word Explainer")
        threading.Thread(target=self.icon.run, kwargs={"setup": setup}, daemon=True).start()

    def notify(self, message: str) -> None:
        try:
            self.icon.notify(message, "Word Explainer")
        except Exception:  # noqa: BLE001 - notifications are optional
            pass

    def refresh(self) -> None:
        self.icon.update_menu()

    def stop(self) -> None:
        self.icon.stop()
