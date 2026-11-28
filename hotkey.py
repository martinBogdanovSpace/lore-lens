"""System-wide hotkey using Windows RegisterHotKey (works while a game has focus, no admin needed)."""
import ctypes
import threading
from ctypes import wintypes
from typing import Callable

user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32
user32.GetMessageW.argtypes = [ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT]
user32.PostThreadMessageW.argtypes = [wintypes.DWORD, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
user32.RegisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int, wintypes.UINT, wintypes.UINT]

MODIFIERS = {"alt": 0x1, "ctrl": 0x2, "control": 0x2, "shift": 0x4, "win": 0x8}
MOD_NOREPEAT = 0x4000
WM_HOTKEY, WM_QUIT = 0x0312, 0x0012
SPECIAL_KEYS = {"space": 0x20, "tab": 0x09, "insert": 0x2D, "home": 0x24, "end": 0x23,
                "pageup": 0x21, "pagedown": 0x22, "pause": 0x13, "`": 0xC0}


def parse_hotkey(text: str) -> tuple[int, int]:
    """'ctrl+alt+e' -> (modifier flags, virtual key code). Raises ValueError if invalid."""
    parts = [p for p in text.lower().replace(" ", "").split("+") if p]
    if len(parts) < 2:
        raise ValueError("Use at least one modifier, e.g. ctrl+alt+e")
    *mods, key = parts
    flags = 0
    for m in mods:
        if m not in MODIFIERS:
            raise ValueError(f"Unknown modifier '{m}' (use ctrl, alt, shift, win)")
        flags |= MODIFIERS[m]
    if len(key) == 1 and key.isalnum():
        vk = ord(key.upper())
    elif key.startswith("f") and key[1:].isdigit() and 1 <= int(key[1:]) <= 24:
        vk = 0x6F + int(key[1:])
    elif key in SPECIAL_KEYS:
        vk = SPECIAL_KEYS[key]
    else:
        raise ValueError(f"Unknown key '{key}'")
    return flags, vk


MODIFIER_VKS = {0x10, 0x11, 0x12, 0x5B, 0x5C, 0xA0, 0xA1, 0xA2, 0xA3, 0xA4, 0xA5}  # shift/ctrl/alt/win keys


def key_name(vk: int) -> str | None:
    """Virtual key code -> the name parse_hotkey understands ('e', 'f5', 'space'); None if not usable."""
    if 0x30 <= vk <= 0x39 or 0x41 <= vk <= 0x5A:
        return chr(vk).lower()
    if 0x70 <= vk <= 0x87:
        return f"f{vk - 0x6F}"
    return next((name for name, code in SPECIAL_KEYS.items() if code == vk), None)


def held_modifiers() -> list[str]:
    """Modifier keys held right now, in hotkey order."""
    down = lambda vk: user32.GetAsyncKeyState(vk) & 0x8000  # noqa: E731
    mods = [("ctrl", 0x11), ("alt", 0x12), ("shift", 0x10)]
    held = [name for name, vk in mods if down(vk)]
    if down(0x5B) or down(0x5C):
        held.append("win")
    return held


def pretty(hotkey: str) -> str:
    """'ctrl+alt+e' -> 'Ctrl + Alt + E'."""
    return " + ".join(p.upper() if len(p) == 1 else p.capitalize() for p in hotkey.split("+") if p)


class HotkeyListener:
    def __init__(self, hotkey: str, callback: Callable[[], None]):
        self.hotkey = hotkey
        self.callback = callback
        self._thread: threading.Thread | None = None
        self._thread_id = 0
        self._ready = threading.Event()
        self.ok = False

    def start(self) -> bool:
        """Registers the hotkey; False if it's invalid or another program already uses it."""
        flags, vk = parse_hotkey(self.hotkey)
        self._ready.clear()
        self._thread = threading.Thread(target=self._run, args=(flags, vk), daemon=True)
        self._thread.start()
        self._ready.wait(2)
        return self.ok

    def _run(self, flags: int, vk: int) -> None:
        self._thread_id = kernel32.GetCurrentThreadId()
        self.ok = bool(user32.RegisterHotKey(None, 1, flags | MOD_NOREPEAT, vk))
        self._ready.set()
        if not self.ok:
            return
        msg = wintypes.MSG()
        while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            if msg.message == WM_HOTKEY:
                self.callback()
        user32.UnregisterHotKey(None, 1)

    def stop(self) -> None:
        if self._thread and self._thread.is_alive():
            user32.PostThreadMessageW(self._thread_id, WM_QUIT, 0, 0)
            self._thread.join(2)
