"""Word Explainer: press the hotkey, drag over text, click a word, get a Bulgarian explanation."""
import ctypes
import logging
import queue
import sys
import tkinter as tk

from PIL import ImageTk

import i18n
from capture import enable_dpi_awareness
from hotkey import HotkeyListener
from i18n import t
from settings import APP_DIR, load_config, save_config

log = logging.getLogger("word_explainer")


class App:
    def __init__(self):
        enable_dpi_awareness()
        self.config = load_config()
        i18n.set_language(self.config)
        self.root = tk.Tk()
        self.root.withdraw()
        self.root.report_callback_exception = self._tk_error

        from tray import Tray, make_icon  # after Tk exists
        self.icon_photo = ImageTk.PhotoImage(make_icon(32))
        self.root.iconphoto(True, self.icon_photo)

        self._ui_queue: queue.Queue = queue.Queue()
        from service import ExplainService
        self.service = ExplainService(lambda: self.config, self.run_in_ui)
        self.popup = None
        self.selector = None
        self.settings_window = None

        self.tray = Tray(self)
        self.hotkey = HotkeyListener(self.config["hotkey"], lambda: self.run_in_ui(self.start_capture))
        hotkey_ok = self._start_hotkey()
        hotkey_name = self.config["hotkey"].upper()
        self.tray.start(t("running", hotkey=hotkey_name) if hotkey_ok else t("hotkey_taken", hotkey=hotkey_name))
        self.root.after(30, self._poll)
        if not self.config.get("api_key"):
            self.root.after(500, self.open_settings)

    # ---------- threading ----------
    def run_in_ui(self, fn, *args) -> None:
        """Safe from any thread: runs fn(*args) on the Tk thread."""
        self._ui_queue.put((fn, args))

    def _poll(self) -> None:
        while True:
            try:
                fn, args = self._ui_queue.get_nowait()
            except queue.Empty:
                break
            try:
                fn(*args)
            except Exception:  # noqa: BLE001
                log.exception("UI task failed")
        self.root.after(30, self._poll)

    def _tk_error(self, exc, value, tb) -> None:
        log.error("Tk callback error", exc_info=(exc, value, tb))

    # ---------- main flow ----------
    def _start_hotkey(self) -> bool:
        try:
            return self.hotkey.start()
        except ValueError as e:
            log.error("bad hotkey: %s", e)
            return False

    def start_capture(self) -> None:
        if self.selector is not None:
            return  # already selecting
        if self.popup:
            self.popup.close()
            self.popup = None
        from selector import RegionSelector
        try:
            self.selector = RegionSelector(self.root, self._on_region, self._on_cancel)
        except Exception:  # noqa: BLE001
            log.exception("could not start selection")
            self.selector = None
            self.tray.notify(t("capture_failed"))

    def _on_cancel(self) -> None:
        self.selector = None

    def _on_region(self, image, screen_box) -> None:
        self.selector = None
        from ocr import recognize
        from popup import ResultPopup
        try:
            result = recognize(image, self.config.get("ocr", {}).get("upscale", 2),
                               self.config.get("source_language", "en-US"))
        except Exception as e:  # noqa: BLE001
            log.exception("OCR failed")
            self.tray.notify(t("ocr_failed", error=e))
            return
        self.popup = ResultPopup(self, result, screen_box)

    # ---------- settings ----------
    def open_settings(self) -> None:
        if self.settings_window and self.settings_window.win.winfo_exists():
            self.settings_window.win.lift()
            self.settings_window.win.focus_force()
            return
        from settings_window import SettingsWindow
        self.settings_window = SettingsWindow(self)

    def apply_config(self, new_config: dict) -> None:
        hotkey_changed = new_config["hotkey"] != self.config["hotkey"]
        self.config = new_config
        save_config(new_config)
        i18n.set_language(new_config)
        if hotkey_changed:
            self.hotkey.stop()
            self.hotkey = HotkeyListener(new_config["hotkey"], lambda: self.run_in_ui(self.start_capture))
            if not self._start_hotkey():
                self.tray.notify(t("hotkey_taken", hotkey=new_config["hotkey"].upper()))
        self.tray.refresh()

    def set_profile(self, name: str) -> None:
        self.config["active_profile"] = name
        save_config(self.config)
        self.tray.refresh()

    def quit(self) -> None:
        self.hotkey.stop()
        self.tray.stop()
        self.root.destroy()

    def run(self) -> None:
        self.root.mainloop()


def _single_instance() -> bool:
    """False if Word Explainer is already running."""
    ctypes.windll.kernel32.CreateMutexW(None, False, "WordExplainer_SingleInstance")
    return ctypes.windll.kernel32.GetLastError() != 183  # ERROR_ALREADY_EXISTS


def self_test() -> int:
    """Loads every module and runs OCR once; result goes to app.log. Used to check the .exe build."""
    from PIL import Image, ImageDraw, ImageFont
    import fallback, popup, selector, service, settings_window, tray  # noqa: F401
    from ocr import recognize
    img = Image.new("RGB", (500, 60), (20, 20, 20))
    ImageDraw.Draw(img).text((10, 15), "The Warp is dangerous", fill=(230, 230, 230),
                             font=ImageFont.truetype("arial.ttf", 24))
    text = recognize(img).text
    log.info("selftest OCR: %r", text)
    return 0 if "Warp" in text else 1


def main() -> int:
    logging.basicConfig(filename=APP_DIR / "app.log", level=logging.INFO, encoding="utf-8",
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    sys.excepthook = lambda *exc: log.critical("crash", exc_info=exc)
    if "--selftest" in sys.argv:
        try:
            return self_test()
        except Exception:  # noqa: BLE001
            log.exception("selftest failed")
            return 1
    if not _single_instance():
        i18n.set_language(load_config())
        ctypes.windll.user32.MessageBoxW(None, t("already_running"), "Word Explainer", 0x40)
        return 0
    log.info("starting")
    App().run()
    log.info("stopped")
    return 0


if __name__ == "__main__":
    sys.exit(main())
