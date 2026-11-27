"""Settings window: languages, hotkey, font size."""
import copy
import tkinter as tk
from tkinter import messagebox, ttk
from typing import TYPE_CHECKING

from capture import work_area_at
from hotkey import parse_hotkey
from i18n import UI_LANGUAGE_NAMES, t
from languages import EXPLANATION_LANGUAGES
from ocr import available_languages, language_name

if TYPE_CHECKING:
    from main import App


class SettingsWindow:
    def __init__(self, app: "App"):
        self.app = app
        self.config = copy.deepcopy(app.config)

        self.win = tk.Toplevel(app.root)
        self.win.title(t("s_title"))
        self.win.iconphoto(False, app.icon_photo)
        self.win.resizable(False, False)
        frm = ttk.Frame(self.win, padding=16)
        frm.pack(fill="both", expand=True)
        frm.columnconfigure(1, weight=1)
        self.row = 0

        # --- Languages ---
        ttk.Label(frm, text=t("s_languages"), font=("Segoe UI", 11, "bold")).grid(
            row=self.row, column=0, sticky="w", pady=(0, 4))
        self.row += 1
        self.ocr_langs = {name: tag for tag, name in available_languages()}
        current_tag = self.config.get("source_language", "en-US")
        if current_tag not in self.ocr_langs.values():
            self.ocr_langs[language_name(current_tag)] = current_tag
        self.source_var = tk.StringVar(value=next(n for n, tg in self.ocr_langs.items() if tg == current_tag))
        self._combo(frm, t("s_text_lang"), self.source_var, sorted(self.ocr_langs))
        ttk.Label(frm, text=t("s_text_lang_hint"), foreground="#777").grid(row=self.row, column=1, sticky="w")
        self.row += 1

        self.language = tk.StringVar(value=self.config["explanation_language"])
        self._combo(frm, t("s_expl_lang"), self.language, sorted(EXPLANATION_LANGUAGES))

        self.ui_names = {(name or t("s_auto")): code for code, name in UI_LANGUAGE_NAMES.items()}
        current_ui = self.config.get("ui_language", "auto")
        self.ui_var = tk.StringVar(value=next((n for n, c in self.ui_names.items() if c == current_ui), t("s_auto")))
        self._combo(frm, t("s_ui_lang"), self.ui_var, list(self.ui_names))

        # --- Controls ---
        ttk.Separator(frm).grid(row=self.row, column=0, columnspan=2, sticky="ew", pady=10)
        self.row += 1
        ttk.Label(frm, text=t("s_hotkey")).grid(row=self.row, column=0, sticky="w", pady=3, padx=(0, 12))
        self.hotkey = tk.StringVar(value=self.config["hotkey"])
        ttk.Entry(frm, textvariable=self.hotkey, width=20).grid(row=self.row, column=1, sticky="w")
        self.row += 1
        ttk.Label(frm, text=t("s_font")).grid(row=self.row, column=0, sticky="w", pady=3, padx=(0, 12))
        self.font_size = tk.IntVar(value=self.config.get("font_size", 11))
        ttk.Spinbox(frm, from_=8, to=20, textvariable=self.font_size, width=6).grid(
            row=self.row, column=1, sticky="w")
        self.row += 1

        buttons = ttk.Frame(frm)
        buttons.grid(row=self.row, column=0, columnspan=2, sticky="e", pady=(16, 0))
        ttk.Button(buttons, text=t("s_cancel"), command=self.win.destroy).pack(side="right")
        ttk.Button(buttons, text=t("s_save"), command=self._save).pack(side="right", padx=(0, 6))

        self._center()
        self.win.lift()
        self.win.focus_force()

    def _combo(self, frm, label: str, var: tk.StringVar, values: list[str]) -> None:
        ttk.Label(frm, text=label).grid(row=self.row, column=0, sticky="w", pady=3, padx=(0, 12))
        ttk.Combobox(frm, textvariable=var, state="readonly", width=30, values=values).grid(
            row=self.row, column=1, sticky="w")
        self.row += 1

    def _center(self) -> None:
        self.win.update_idletasks()
        left, top, right, bottom = work_area_at(*self.win.winfo_pointerxy())
        w, h = self.win.winfo_reqwidth(), self.win.winfo_reqheight()
        self.win.geometry(f"+{left + (right - left - w) // 2}+{top + (bottom - top - h) // 3}")

    def _save(self) -> None:
        hotkey = self.hotkey.get().strip().lower()
        try:
            parse_hotkey(hotkey)
        except ValueError as e:
            messagebox.showerror(t("s_hotkey"), str(e), parent=self.win)
            return
        self.config.update(
            explanation_language=self.language.get() or "English",
            source_language=self.ocr_langs.get(self.source_var.get(), "en-US"),
            ui_language=self.ui_names.get(self.ui_var.get(), "auto"),
            hotkey=hotkey,
            font_size=max(8, min(20, int(self.font_size.get() or 11))),
        )
        self.app.apply_config(self.config)
        self.win.destroy()
