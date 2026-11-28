"""Full-screen 'freeze frame' overlay where you drag a box over the text you want."""
import ctypes
import time
import tkinter as tk
from typing import Callable

from PIL import Image, ImageEnhance, ImageTk

from capture import grab_virtual_screen
from i18n import t

MIN_SIZE = 6  # px; smaller drags count as a cancel


class RegionSelector:
    """Shows a dimmed screenshot of all monitors; the dragged area is shown bright.

    on_done(image_of_area, (left, top, right, bottom) in screen coordinates) or on_cancel().
    """

    def __init__(self, root: tk.Tk, on_done: Callable, on_cancel: Callable):
        self.on_done, self.on_cancel = on_done, on_cancel
        self.shot, self.left, self.top = grab_virtual_screen()
        self.start: tuple[int, int] | None = None
        self.bright_photo = None
        self._last_draw = 0.0

        self.win = tk.Toplevel(root)
        self.win.overrideredirect(True)
        self.win.attributes("-topmost", True)
        self.win.geometry(f"{self.shot.width}x{self.shot.height}+{self.left}+{self.top}")

        self.canvas = tk.Canvas(self.win, width=self.shot.width, height=self.shot.height,
                                highlightthickness=0, cursor="crosshair", bg="black")
        self.canvas.pack()
        self.dim_photo = ImageTk.PhotoImage(ImageEnhance.Brightness(self.shot).enhance(0.45))
        self.canvas.create_image(0, 0, anchor="nw", image=self.dim_photo)
        self.bright_id = self.canvas.create_image(0, 0, anchor="nw")
        self.rect_id = self.canvas.create_rectangle(0, 0, 0, 0, outline="#f0c35a", width=2, state="hidden")

        # Hint text that follows the cursor (dark copy underneath so it stays readable on bright text).
        font = ("Segoe UI", 11, "bold")
        self.hint_shadow = self.canvas.create_text(0, 0, fill="black", font=font, text=t("selector_hint"))
        self.hint = self.canvas.create_text(0, 0, fill="white", font=font, text=t("selector_hint"))
        px, py = self.win.winfo_pointerxy()
        self._move_hint(px - self.left, py - self.top)

        self.canvas.bind("<Motion>", lambda e: self._move_hint(e.x, e.y))
        self.canvas.bind("<ButtonPress-1>", self._press)
        self.canvas.bind("<B1-Motion>", self._drag)
        self.canvas.bind("<ButtonRelease-1>", self._release)
        self.win.bind("<Escape>", lambda e: self._finish(None))
        self.canvas.bind("<ButtonPress-3>", lambda e: self._finish(None))  # right click cancels too

        self.win.update_idletasks()
        self._bring_to_front()

    def _bring_to_front(self) -> None:
        self.win.lift()
        self.win.focus_force()
        try:
            hwnd = ctypes.windll.user32.GetParent(self.win.winfo_id()) or self.win.winfo_id()
            ctypes.windll.user32.SetForegroundWindow(hwnd)
        except (AttributeError, OSError):
            pass

    def _move_hint(self, x: int, y: int) -> None:
        """Keeps the hint just above the cursor, below it near the top edge, and inside the screen."""
        x0, y0, x1, y1 = self.canvas.bbox(self.hint)
        half_w, half_h = (x1 - x0) / 2, (y1 - y0) / 2
        hx = min(max(x, half_w + 4), self.shot.width - half_w - 4)
        hy = y - 28 if y - 28 - half_h > 0 else y + 34
        self.canvas.coords(self.hint_shadow, hx + 1, hy + 1)
        self.canvas.coords(self.hint, hx, hy)
        self.canvas.tag_raise(self.hint_shadow)
        self.canvas.tag_raise(self.hint)

    def _box(self, x: int, y: int) -> tuple[int, int, int, int]:
        x0, y0 = self.start
        x = min(max(x, 0), self.shot.width)
        y = min(max(y, 0), self.shot.height)
        return min(x0, x), min(y0, y), max(x0, x), max(y0, y)

    def _press(self, e: tk.Event) -> None:
        self.start = (e.x, e.y)
        self.canvas.itemconfigure(self.rect_id, state="normal")

    def _drag(self, e: tk.Event) -> None:
        self._move_hint(e.x, e.y)
        if not self.start:
            return
        box = self._box(e.x, e.y)
        self.canvas.coords(self.rect_id, *box)
        now = time.perf_counter()
        if now - self._last_draw > 0.03 and box[2] - box[0] > 1 and box[3] - box[1] > 1:
            self._last_draw = now
            self.bright_photo = ImageTk.PhotoImage(self.shot.crop(box))
            self.canvas.itemconfigure(self.bright_id, image=self.bright_photo)
            self.canvas.coords(self.bright_id, box[0], box[1])
            self.canvas.tag_raise(self.rect_id)

    def _release(self, e: tk.Event) -> None:
        if not self.start:
            return
        box = self._box(e.x, e.y)
        if box[2] - box[0] < MIN_SIZE or box[3] - box[1] < MIN_SIZE:
            self._finish(None)
        else:
            self._finish(box)

    def _finish(self, box) -> None:
        self.win.destroy()
        if box is None:
            self.on_cancel()
            return
        image: Image.Image = self.shot.crop(box)
        screen_box = (box[0] + self.left, box[1] + self.top, box[2] + self.left, box[3] + self.top)
        self.on_done(image, screen_box)
