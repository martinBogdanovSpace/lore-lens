"""The result window: clickable words from the selection + the explanation."""
import math
import string
import tkinter as tk
import tkinter.font as tkfont
import webbrowser
from typing import TYPE_CHECKING
from urllib.parse import quote_plus

from capture import work_area_at
from i18n import t
from ocr import OcrResult
from service import Result

if TYPE_CHECKING:
    from main import App

BG, PANEL, FG, MUTED, ACCENT, SELECT = "#1d1c21", "#26252b", "#ebe7df", "#8f8a80", "#e3b453", "#4a3f22"
STRIP = string.punctuation + "“”‘’«»—–…"
WIDTH_CHARS = 58


def clean_word(token: str) -> str:
    return token.strip(STRIP)


class ResultPopup:
    def __init__(self, app: "App", ocr: OcrResult, screen_box: tuple[int, int, int, int]):
        self.app = app
        self.screen_box = screen_box
        size = app.config.get("font_size", 11)
        self.font = ("Segoe UI", size)
        self.tokens = [w.text for w in ocr.words]
        self.sentence = " ".join(" ".join(self.tokens).split())
        self.anchor: int | None = None
        self.selection: tuple[int, int] | None = None
        self.request_id = 0
        self.current: Result | None = None
        self.closed = False

        self.win = tk.Toplevel(app.root)
        self.win.overrideredirect(True)
        self.win.attributes("-topmost", True)
        self.win.configure(bg=ACCENT)  # 1px gold border
        outer = tk.Frame(self.win, bg=BG, padx=12, pady=8)
        outer.pack(padx=1, pady=1, fill="both", expand=True)

        # header: title (drag to move) + close button
        header = tk.Frame(outer, bg=BG)
        header.pack(fill="x")
        title = tk.Label(header, text="Lore Lens", bg=BG, fg=MUTED, font=("Segoe UI", size - 2))
        title.pack(side="left")
        close = tk.Label(header, text="✕", bg=BG, fg=MUTED, font=("Segoe UI", size), cursor="hand2", padx=4)
        close.pack(side="right")
        close.bind("<Button-1>", lambda e: self.close())
        close.bind("<Enter>", lambda e: close.configure(fg=FG))
        close.bind("<Leave>", lambda e: close.configure(fg=MUTED))
        for w in (header, title):
            w.bind("<ButtonPress-1>", self._drag_start)
            w.bind("<B1-Motion>", self._drag_move)

        # the selected text, every word clickable
        self.words = tk.Text(outer, bg=PANEL, fg=FG, font=(self.font[0], size + 1), wrap="word",
                             width=WIDTH_CHARS, height=1, relief="flat", padx=8, pady=6,
                             cursor="hand2", highlightthickness=0, borderwidth=0)
        self.words.pack(fill="x", pady=(6, 2))
        self.words.tag_configure("selected", background=SELECT, foreground=ACCENT)
        self.words.tag_configure("hover", underline=True)
        for i, token in enumerate(self.tokens):
            tag = f"w{i}"
            self.words.insert("end", token, (tag,))
            self.words.insert("end", " ")
            self.words.tag_bind(tag, "<Button-1>", lambda e, i=i: self._click(i, shift=bool(e.state & 0x1)))
            self.words.tag_bind(tag, "<Enter>", lambda e, t=tag: self.words.tag_add("hover", f"{t}.first", f"{t}.last"))
            self.words.tag_bind(tag, "<Leave>", lambda e: self.words.tag_remove("hover", "1.0", "end"))
        if not self.tokens:
            self.words.insert("end", t("no_text"))
        self.words.configure(state="disabled")

        self.hint = tk.Label(outer, text=t("popup_hint"),
                             bg=BG, fg=MUTED, font=("Segoe UI", size - 2), anchor="w")
        self.hint.pack(fill="x")

        # explanation
        self.body = tk.Text(outer, bg=BG, fg=FG, font=self.font, wrap="word", width=WIDTH_CHARS, height=1,
                            relief="flat", padx=2, pady=4, highlightthickness=0, borderwidth=0, cursor="arrow")
        self.body.tag_configure("head", font=(self.font[0], size + 4, "bold"), foreground=ACCENT)
        self.body.tag_configure("trans", font=(self.font[0], size + 3), foreground=FG)
        self.body.tag_configure("label", font=(self.font[0], size - 1, "bold"), foreground=MUTED, spacing1=8)
        self.body.tag_configure("italic", font=(self.font[0], size, "italic"))
        self.body.tag_configure("muted", foreground=MUTED)
        self.body.tag_configure("original", foreground=MUTED, font=(self.font[0], size - 1, "italic"))
        self.body.tag_configure("error", foreground="#ff8a7a")

        # footer: status + buttons
        footer = tk.Frame(outer, bg=BG)
        footer.pack(fill="x", side="bottom", pady=(6, 0))
        self.status = tk.Label(footer, text="", bg=BG, fg=MUTED, font=("Segoe UI", size - 2), anchor="w")
        self.status.pack(side="left", fill="x", expand=True)
        self.search_btn = self._button(footer, t("search_online"), self._search)
        self.copy_btn = self._button(footer, t("copy"), self._copy)

        self.win.bind("<Escape>", lambda e: self.close())
        self.win.bind("<FocusOut>", self._focus_out)
        # Mouse wheel scrolls the explanation from anywhere in the popup (the sentence box scrolls itself).
        self.words.bind("<MouseWheel>", lambda e: self._wheel(self.words, e))
        self.body.bind("<MouseWheel>", lambda e: self._wheel(self.body, e))
        self.win.bind("<MouseWheel>", lambda e: self._wheel(self.body, e))

        self._fit_width()
        self._place()
        self._fit_words()  # needs the real width, so after the first layout
        self._place()
        if len(self.tokens) == 1:
            self._click(0)
        self.win.after(10, self._focus)

    # ---------- layout helpers ----------
    def _button(self, parent, text, command) -> tk.Label:
        b = tk.Label(parent, text=text, bg=PANEL, fg=FG, font=("Segoe UI", self.font[1] - 1),
                     padx=10, pady=2, cursor="hand2")
        b.pack(side="right", padx=(6, 0))
        b.bind("<Button-1>", lambda e: command())
        b.bind("<Enter>", lambda e: b.configure(bg=SELECT))
        b.bind("<Leave>", lambda e: b.configure(bg=PANEL))
        return b

    def _fit_height(self, text: tk.Text, max_lines: int) -> None:
        """Size a Text widget to its content, measured in real pixels after layout."""
        self.win.update()  # window must be mapped, or text wraps at 1px width
        pixels = text.count("1.0", "end-1c", "ypixels")
        pixels = pixels[0] if isinstance(pixels, tuple) else (pixels or 0)
        line = tkfont.Font(font=text.cget("font")).metrics("linespace")
        text.configure(height=max(1, min(max_lines, math.ceil(pixels / line) + 1)))

    def _fit_width(self) -> None:
        """Narrower text on screens where 58 characters wouldn't fit (small screen + big font or scaling)."""
        left, _, right, _ = work_area_at(*self.screen_box[:2])
        char = max(tkfont.Font(font=(self.font[0], self.font[1] + 1)).measure("0"), 1)
        chars = max(20, min(WIDTH_CHARS, (right - left - 80) // char))
        self.words.configure(width=chars)
        self.body.configure(width=chars)

    def _fit_words(self) -> None:
        """Up to 6 lines; fewer on short screens so the explanation keeps room (the rest scrolls)."""
        _, top, _, bottom = work_area_at(*self.screen_box[:2])
        line = tkfont.Font(font=self.words.cget("font")).metrics("linespace")
        self._fit_height(self.words, max(2, min(6, (bottom - top) // line // 5)))

    def _fit_body(self) -> None:
        """As tall as the explanation, but never taller than the screen; the rest scrolls."""
        if not self.body.winfo_ismapped():
            self.body.pack(fill="both", expand=True, after=self.hint)
        self.body.configure(height=1)
        self.win.update_idletasks()
        _, top, _, bottom = work_area_at(*self.screen_box[:2])
        rest = self.win.winfo_reqheight() - self.body.winfo_reqheight()  # header, sentence, footer
        line = tkfont.Font(font=self.body.cget("font")).metrics("linespace")
        room = (bottom - top - rest - 16) // line
        self._fit_height(self.body, max(3, min(20, room)))
        self._place(keep_position=True)

    def _wheel(self, text: tk.Text, e) -> str:
        text.yview_scroll(-1 if e.delta > 0 else 1, "units")
        return "break"

    def _body_clipped(self) -> bool:
        self.win.update_idletasks()
        return self.body.yview()[1] < 0.999

    def _place(self, keep_position: bool = False) -> None:
        """Below the selection (or above if there's no room), kept inside the monitor."""
        self.win.update_idletasks()
        w, h = self.win.winfo_reqwidth(), self.win.winfo_reqheight()
        left, top, right, bottom = work_area_at(*self.screen_box[:2])
        if keep_position:
            x, y = self.win.winfo_x(), self.win.winfo_y()
        else:
            x = self.screen_box[0]
            y = self.screen_box[3] + 8
            if y + h > bottom:
                y = self.screen_box[1] - h - 8
        x = max(left, min(x, right - w))
        y = max(top, min(y, bottom - h))
        self.win.geometry(f"+{x}+{y}")

    def _focus(self) -> None:
        if not self.closed:
            self.win.lift()
            self.win.focus_force()

    def _drag_start(self, e) -> None:
        self._drag_offset = (e.x_root - self.win.winfo_x(), e.y_root - self.win.winfo_y())

    def _drag_move(self, e) -> None:
        dx, dy = self._drag_offset
        self.win.geometry(f"+{e.x_root - dx}+{e.y_root - dy}")

    def _focus_out(self, e) -> None:
        # Closes when you click another window (e.g. back into the game).
        def check():
            if self.closed:
                return
            try:
                if self.win.focus_get() is None:
                    self.close()
            except (KeyError, tk.TclError):
                self.close()
        self.win.after(150, check)

    # ---------- word selection ----------
    def _click(self, i: int, shift: bool = False) -> None:
        if shift and self.anchor is not None:
            self.selection = (min(self.anchor, i), max(self.anchor, i))
        else:
            self.anchor = i
            self.selection = (i, i)
        self.words.tag_remove("selected", "1.0", "end")
        a, b = self.selection
        self.words.tag_add("selected", f"w{a}.first", f"w{b}.last")
        self._ask()

    def _phrase(self) -> str:
        a, b = self.selection
        parts = [clean_word(t) for t in self.tokens[a:b + 1]]
        return " ".join(p for p in parts if p) or self.tokens[a]

    def _ask(self) -> None:
        if not self.selection:
            return
        self.request_id += 1
        request = self.request_id
        phrase = self._phrase()
        self._show_text([(phrase, "head"), ("\n", ""), (t("looking_up"), "muted")])
        self.status.configure(text="")
        self.app.service.explain_async(phrase, self.sentence,
                                       lambda result, error: self._show_result(request, result, error))

    def _search(self) -> None:
        """Web search for the selected word (useful for names and game terms)."""
        phrase = self._phrase() if self.selection else self.sentence
        if phrase:
            webbrowser.open(f"https://www.google.com/search?q={quote_plus(phrase + ' meaning')}")

    # ---------- showing results ----------
    def _show_text(self, parts: list[tuple[str, str]]) -> None:
        self.body.configure(state="normal")
        self.body.delete("1.0", "end")
        for text, tag in parts:
            self.body.insert("end", text, (tag,) if tag else ())
        self.body.configure(state="disabled")
        self._fit_body()

    def _show_result(self, request: int, result: Result | None, error: str | None) -> None:
        if self.closed or request != self.request_id:
            return  # popup closed, or a newer word was clicked meanwhile
        if error:
            self.current = None
            self._show_text([(self._phrase(), "head"), ("\n", ""), (error, "error")])
            return
        self.current = result
        parts = [(result.word or self._phrase(), "head")]
        if result.translation:
            parts += [("  —  ", "muted"), (result.translation, "trans")]
        if result.part_of_speech:
            parts += [(f"  ({result.part_of_speech})", "muted")]
        if result.found:
            parts += [(f"\n{t('meaning')}\n", "label"), (result.meaning, "")]
            if result.meaning_original and result.meaning_original != result.meaning:
                parts += [("\n" + result.meaning_original, "original")]
            if result.example:
                parts += [(f"\n{t('example')}\n", "label"), (result.example, "italic")]
            if result.synonyms:
                parts += [(f"\n{t('synonyms')}\n", "label"), (", ".join(result.synonyms), "")]
        else:
            parts += [("\n" + t("not_found"), "muted")]
        if result.sentence_translation:
            parts += [(f"\n{t('sentence')}\n", "label"), (result.sentence_translation, "")]
        self._show_text(parts)
        status = [t("source", name=result.source)] if result.source else []
        if result.from_cache:
            status.append(t("from_cache"))
        if self._body_clipped():
            status.append(t("scroll_more"))
        self.status.configure(text="  ·  ".join(status))
        self._place(keep_position=True)

    def _copy(self) -> None:
        r = self.current
        if not r:
            return
        text = f"{r.word} — {r.translation}" if r.translation else r.word
        if r.found:
            text += f"\n\n{r.meaning}"
            if r.example:
                text += f"\n\n{t('example')}: {r.example}"
        if r.sentence_translation:
            text += f"\n\n{t('sentence')}: {r.sentence_translation}"
        self.win.clipboard_clear()
        self.win.clipboard_append(text)
        self.copy_btn.configure(text=t("copied"))
        self.win.after(1200, lambda: None if self.closed else self.copy_btn.configure(text=t("copy")))

    def close(self) -> None:
        if not self.closed:
            self.closed = True
            self.win.destroy()
