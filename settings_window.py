"""Settings window: explanation language, hotkey (recorded by pressing it), font size."""
import copy
import tkinter as tk
from tkinter import ttk
from typing import TYPE_CHECKING

from capture import work_area_at
from hotkey import MODIFIER_VKS, held_modifiers, key_name, pretty
from i18n import t
from languages import EXPLANATION_LANGUAGES

if TYPE_CHECKING:
    from main import App

MUTED, ACTIVE = "#777", "#b07d12"


class SettingsWindow:
    def __init__(self, app: "App"):
        self.app = app
        self.config = copy.deepcopy(app.config)
        self.recording = False

        self.win = tk.Toplevel(app.root)
        self.win.title(t("s_title"))
        self.win.iconphoto(False, app.icon_photo)
        self.win.resizable(False, False)
        self.win.protocol("WM_DELETE_WINDOW", self._close)
        frm = ttk.Frame(self.win, padding=16)
        frm.pack(fill="both", expand=True)
        frm.columnconfigure(1, weight=1)
        self.row = 0

        self.language = tk.StringVar(value=self.config["explanation_language"])
        self._label(frm, t("s_expl_lang"))
        ttk.Combobox(frm, textvariable=self.language, state="readonly", width=30,
                     values=sorted(EXPLANATION_LANGUAGES)).grid(row=self.row, column=1, sticky="w")
        self.row += 1

        # Hotkey: click the box, then press the combination.
        self.hotkey = self.config["hotkey"]
        self._label(frm, t("s_hotkey"))
        self.hotkey_box = tk.Label(frm, text=pretty(self.hotkey), width=24, anchor="w", padx=6, pady=3,
                                   relief="solid", borderwidth=1, bg="white", cursor="hand2",
                                   takefocus=True, font=("Segoe UI", 10))
        self.hotkey_box.grid(row=self.row, column=1, sticky="w")
        self.hotkey_box.bind("<Button-1>", lambda e: self._start_recording())
        self.hotkey_box.bind("<KeyPress>", self._key)
        self.hotkey_box.bind("<FocusOut>", lambda e: self._stop_recording())
        self.row += 1
        self.hotkey_hint = ttk.Label(frm, text=t("s_hotkey_hint"), foreground=MUTED)
        self.hotkey_hint.grid(row=self.row, column=1, sticky="w")
        self.row += 1

        self._label(frm, t("s_font"))
        self.font_size = tk.IntVar(value=self.config.get("font_size", 11))
        ttk.Spinbox(frm, from_=8, to=20, textvariable=self.font_size, width=6).grid(
            row=self.row, column=1, sticky="w", pady=(6, 0))
        self.row += 1

        buttons = ttk.Frame(frm)
        buttons.grid(row=self.row, column=0, columnspan=2, sticky="e", pady=(16, 0))
        ttk.Button(buttons, text=t("s_cancel"), command=self._close).pack(side="right")
        ttk.Button(buttons, text=t("s_save"), command=self._save).pack(side="right", padx=(0, 6))

        self._center()
        self.win.lift()
        self.win.focus_force()

    def _label(self, frm, text: str) -> None:
        ttk.Label(frm, text=text).grid(row=self.row, column=0, sticky="w", pady=(6, 0), padx=(0, 12))

    def _center(self) -> None:
        self.win.update_idletasks()
        left, top, right, bottom = work_area_at(*self.win.winfo_pointerxy())
        w, h = self.win.winfo_reqwidth(), self.win.winfo_reqheight()
        self.win.geometry(f"+{left + (right - left - w) // 2}+{top + (bottom - top - h) // 3}")

    # ---------- hotkey recording ----------
    def _start_recording(self) -> None:
        if self.recording:
            return
        self.recording = True
        self.app.pause_hotkey()  # otherwise pressing the current hotkey would start a capture
        self.hotkey_box.configure(text=t("s_hotkey_press"), fg=ACTIVE, borderwidth=2)
        self.hotkey_hint.configure(text="")
        self.hotkey_box.focus_set()

    def _stop_recording(self, hint: str = "") -> None:
        if not self.recording:
            return
        self.recording = False
        self.app.resume_hotkey()
        self.hotkey_box.configure(text=pretty(self.hotkey), fg="black", borderwidth=1)
        self.hotkey_hint.configure(text=hint or t("s_hotkey_hint"))

    def _key(self, e: tk.Event) -> str | None:
        if not self.recording:
            return None
        if e.keysym == "Escape":
            self._stop_recording()
            return "break"
        mods = held_modifiers()
        if e.keycode in MODIFIER_VKS:  # only a modifier so far: show it and wait for the key
            self.hotkey_box.configure(text=pretty("+".join(mods)) + " + …")
            return "break"
        key = key_name(e.keycode)
        if key is None:
            return "break"  # a key RegisterHotKey can't use; keep waiting
        if not mods:
            self.hotkey_box.configure(text=t("s_hotkey_need_mod"))
            return "break"
        self.hotkey = "+".join(mods + [key])
        self._stop_recording()
        return "break"

    # ---------- buttons ----------
    def _close(self) -> None:
        self._stop_recording()
        self.win.destroy()

    def _save(self) -> None:
        self._stop_recording()
        try:
            font_size = max(8, min(20, int(self.font_size.get())))
        except (tk.TclError, ValueError):  # box left empty or with text in it
            font_size = 11
        self.config.update(explanation_language=self.language.get() or "English",
                           hotkey=self.hotkey, font_size=font_size)
        self.app.apply_config(self.config)
        self.win.destroy()
