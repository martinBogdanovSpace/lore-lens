"""Settings window: API key, models, languages, hotkey, font size, game profiles."""
import copy
import threading
import tkinter as tk
import webbrowser
from tkinter import messagebox, simpledialog, ttk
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
        self.profiles = self.config["profiles"]
        self.current_profile = self.config["active_profile"]

        self.win = tk.Toplevel(app.root)
        self.win.title(t("s_title"))
        self.win.iconphoto(False, app.icon_photo)
        self.win.minsize(520, 420)
        self.win.protocol("WM_DELETE_WINDOW", self.win.destroy)
        # buttons first, pinned to the bottom, so they're always visible
        buttons = ttk.Frame(self.win, padding=(14, 0, 14, 12))
        buttons.pack(side="bottom", fill="x")
        ttk.Button(buttons, text=t("s_cancel"), command=self.win.destroy).pack(side="right")
        ttk.Button(buttons, text=t("s_save"), command=self._save).pack(side="right", padx=(0, 6))
        frm = ttk.Frame(self.win, padding=14)
        frm.pack(fill="both", expand=True)
        frm.columnconfigure(1, weight=1)
        self.row = 0

        # --- AI ---
        self._heading(frm, t("s_ai"))
        self._label(frm, t("s_api_key"))
        key_row = ttk.Frame(frm)
        key_row.grid(row=self.row, column=1, sticky="ew")
        key_row.columnconfigure(0, weight=1)
        self.api_key = tk.StringVar(value=self.config.get("api_key", ""))
        self.key_entry = ttk.Entry(key_row, textvariable=self.api_key, show="•")
        self.key_entry.grid(row=0, column=0, sticky="ew")
        self.show_key = tk.BooleanVar(value=False)
        ttk.Checkbutton(key_row, text=t("s_show"), variable=self.show_key,
                        command=lambda: self.key_entry.configure(show="" if self.show_key.get() else "•")
                        ).grid(row=0, column=1, padx=(6, 0))
        link = ttk.Label(key_row, text=t("s_get_key"), foreground="#2a6fdb", cursor="hand2")
        link.grid(row=0, column=2, padx=(8, 0))
        link.bind("<Button-1>", lambda e: webbrowser.open("https://aistudio.google.com/apikey"))
        self.row += 1

        self._label(frm, t("s_models"), sticky="nw")
        models_box = ttk.Frame(frm)
        models_box.grid(row=self.row, column=1, sticky="ew")
        models_box.columnconfigure(0, weight=1)
        self.models = tk.Text(models_box, height=3, font=("Consolas", 10), wrap="none")
        self.models.grid(row=0, column=0, sticky="ew")
        self.models.insert("1.0", "\n".join(self.config["models"]))
        ttk.Button(models_box, text=t("s_show_models"), command=self._list_models).grid(
            row=1, column=0, sticky="w", pady=(4, 0))
        self.row += 1

        # --- Languages ---
        self._separator(frm)
        self._heading(frm, t("s_languages"))
        self.ocr_langs = dict((name, tag) for tag, name in available_languages())
        current_tag = self.config.get("source_language", "en-US")
        if current_tag not in self.ocr_langs.values():
            self.ocr_langs[language_name(current_tag)] = current_tag
        self.source_var = tk.StringVar(value=next(n for n, tg in self.ocr_langs.items() if tg == current_tag))
        self._label(frm, t("s_text_lang"))
        ttk.Combobox(frm, textvariable=self.source_var, state="readonly", width=30,
                     values=sorted(self.ocr_langs)).grid(row=self.row, column=1, sticky="w")
        self.row += 1
        ttk.Label(frm, text=t("s_text_lang_hint"), foreground="#777").grid(row=self.row, column=1, sticky="w")
        self.row += 1

        self._label(frm, t("s_expl_lang"))
        self.language = tk.StringVar(value=self.config["explanation_language"])
        ttk.Combobox(frm, textvariable=self.language, state="readonly", width=30,
                     values=sorted(EXPLANATION_LANGUAGES)).grid(row=self.row, column=1, sticky="w")
        self.row += 1

        self.ui_names = {(name or t("s_auto")): code for code, name in UI_LANGUAGE_NAMES.items()}
        current_ui = self.config.get("ui_language", "auto")
        self.ui_var = tk.StringVar(value=next((n for n, c in self.ui_names.items() if c == current_ui), t("s_auto")))
        self._label(frm, t("s_ui_lang"))
        ttk.Combobox(frm, textvariable=self.ui_var, state="readonly", width=30,
                     values=list(self.ui_names)).grid(row=self.row, column=1, sticky="w")
        self.row += 1

        # --- Controls ---
        self._separator(frm)
        self._label(frm, t("s_hotkey"))
        self.hotkey = tk.StringVar(value=self.config["hotkey"])
        ttk.Entry(frm, textvariable=self.hotkey, width=20).grid(row=self.row, column=1, sticky="w")
        self.row += 1
        self._label(frm, t("s_font"))
        self.font_size = tk.IntVar(value=self.config.get("font_size", 11))
        ttk.Spinbox(frm, from_=8, to=20, textvariable=self.font_size, width=6).grid(
            row=self.row, column=1, sticky="w")
        self.row += 1

        # --- Profiles ---
        self._separator(frm)
        ttk.Label(frm, text=t("s_profile"), font=("Segoe UI", 11, "bold")).grid(row=self.row, column=0, sticky="w")
        prof_row = ttk.Frame(frm)
        prof_row.grid(row=self.row, column=1, sticky="ew")
        self.profile_var = tk.StringVar(value=self.current_profile)
        self.profile_box = ttk.Combobox(prof_row, textvariable=self.profile_var, state="readonly", width=24,
                                        values=list(self.profiles))
        self.profile_box.pack(side="left")
        self.profile_box.bind("<<ComboboxSelected>>", self._switch_profile)
        ttk.Button(prof_row, text=t("s_new"), command=self._new_profile).pack(side="left", padx=(6, 0))
        ttk.Button(prof_row, text=t("s_delete"), command=self._delete_profile).pack(side="left", padx=(6, 0))
        self.row += 1

        self._label(frm, t("s_context"), sticky="nw")
        self.context = tk.Text(frm, height=4, wrap="word", font=("Segoe UI", 10))
        self.context.grid(row=self.row, column=1, sticky="nsew", pady=3)
        frm.rowconfigure(self.row, weight=2)
        self.row += 1
        self._label(frm, t("s_glossary"), sticky="nw")
        self.glossary = tk.Text(frm, height=3, wrap="word", font=("Segoe UI", 10))
        self.glossary.grid(row=self.row, column=1, sticky="nsew", pady=3)
        frm.rowconfigure(self.row, weight=1)
        self.row += 1
        ttk.Label(frm, text=t("s_tip"), foreground="#777").grid(row=self.row, column=1, sticky="w")

        self._load_profile_fields()
        self._fit_to_screen()
        self.win.lift()
        self.win.focus_force()

    # ---------- layout helpers ----------
    def _heading(self, frm, text: str) -> None:
        ttk.Label(frm, text=text, font=("Segoe UI", 11, "bold")).grid(row=self.row, column=0, sticky="w")
        self.row += 1

    def _label(self, frm, text: str, sticky: str = "w") -> None:
        ttk.Label(frm, text=text).grid(row=self.row, column=0, sticky=sticky, pady=3, padx=(0, 10))

    def _separator(self, frm) -> None:
        ttk.Separator(frm).grid(row=self.row, column=0, columnspan=2, sticky="ew", pady=8)
        self.row += 1

    def _fit_to_screen(self) -> None:
        self.win.update_idletasks()
        left, top, right, bottom = work_area_at(*self.win.winfo_pointerxy())
        w = min(self.win.winfo_reqwidth(), right - left - 40)
        h = min(self.win.winfo_reqheight(), bottom - top - 60)
        x = left + (right - left - w) // 2
        y = top + max(20, (bottom - top - h) // 2 - 20)
        self.win.geometry(f"{w}x{h}+{x}+{y}")

    # ---------- profiles ----------
    def _store_profile_fields(self) -> None:
        self.profiles[self.current_profile] = {
            "context": self.context.get("1.0", "end").strip(),
            "glossary": self.glossary.get("1.0", "end").strip(),
        }

    def _load_profile_fields(self) -> None:
        p = self.profiles[self.current_profile]
        for widget, value in ((self.context, p.get("context", "")), (self.glossary, p.get("glossary", ""))):
            widget.delete("1.0", "end")
            widget.insert("1.0", value)

    def _switch_profile(self, _event=None) -> None:
        self._store_profile_fields()
        self.current_profile = self.profile_var.get()
        self._load_profile_fields()

    def _new_profile(self) -> None:
        name = simpledialog.askstring(t("s_new_title"), t("s_game_name"), parent=self.win)
        if not name or not name.strip():
            return
        name = name.strip()
        if name in self.profiles:
            messagebox.showinfo(t("s_new_title"), t("s_exists", name=name), parent=self.win)
            return
        self._store_profile_fields()
        self.profiles[name] = {"context": f"{name}, a video game.", "glossary": ""}
        self.profile_box.configure(values=list(self.profiles))
        self.profile_var.set(name)
        self.current_profile = name
        self._load_profile_fields()

    def _delete_profile(self) -> None:
        if len(self.profiles) <= 1:
            messagebox.showinfo(t("s_delete"), t("s_need_one"), parent=self.win)
            return
        if not messagebox.askyesno(t("s_delete"), t("s_delete_q", name=self.current_profile), parent=self.win):
            return
        del self.profiles[self.current_profile]
        self.current_profile = next(iter(self.profiles))
        self.profile_box.configure(values=list(self.profiles))
        self.profile_var.set(self.current_profile)
        self._load_profile_fields()

    # ---------- models ----------
    def _list_models(self) -> None:
        key = self.api_key.get().strip()
        if not key:
            messagebox.showinfo(t("s_models_title"), t("s_paste_key"), parent=self.win)
            return

        def work():
            try:
                from google import genai
                names = [m.name.removeprefix("models/") for m in genai.Client(api_key=key).models.list()
                         if "generateContent" in (getattr(m, "supported_actions", None) or [])]
                text = "\n".join(names) or t("s_no_models")
            except Exception as e:  # noqa: BLE001
                text = t("s_list_failed", error=e)
            self.app.run_in_ui(self._show_models, text)
        threading.Thread(target=work, daemon=True).start()

    def _show_models(self, text: str) -> None:
        top = tk.Toplevel(self.win)
        top.title(t("s_models_title"))
        ttk.Label(top, text=t("s_models_help"), padding=(10, 8)).pack(anchor="w")
        box = tk.Text(top, width=50, height=20, font=("Consolas", 10))
        box.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        box.insert("1.0", text)

    # ---------- save ----------
    def _save(self) -> None:
        hotkey = self.hotkey.get().strip().lower()
        try:
            parse_hotkey(hotkey)
        except ValueError as e:
            messagebox.showerror(t("s_hotkey"), str(e), parent=self.win)
            return
        models = [m.strip() for m in self.models.get("1.0", "end").splitlines() if m.strip()]
        if not models:
            messagebox.showerror(t("s_models_title"), t("s_add_model"), parent=self.win)
            return
        self._store_profile_fields()
        self.config.update(
            api_key=self.api_key.get().strip(),
            models=models,
            explanation_language=self.language.get() or "English",
            source_language=self.ocr_langs.get(self.source_var.get(), "en-US"),
            ui_language=self.ui_names.get(self.ui_var.get(), "auto"),
            hotkey=hotkey,
            font_size=max(8, min(20, int(self.font_size.get() or 11))),
            active_profile=self.current_profile,
            profiles=self.profiles,
        )
        self.app.apply_config(self.config)
        self.win.destroy()
