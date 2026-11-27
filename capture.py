"""Screen capture, monitor geometry and image cleanup before OCR."""
import ctypes
from ctypes import wintypes

import mss
from PIL import Image, ImageOps


def enable_dpi_awareness() -> None:
    """Make screen coordinates match real pixels when Windows display scaling is 125%/150%."""
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)  # per-monitor DPI aware
    except (AttributeError, OSError):
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except (AttributeError, OSError):
            pass


def grab_region(left: int, top: int, width: int, height: int) -> Image.Image:
    """Screenshot of one rectangle of the screen (virtual-desktop coordinates)."""
    with mss.mss() as sct:
        shot = sct.grab({"left": left, "top": top, "width": width, "height": height})
        return Image.frombytes("RGB", shot.size, shot.rgb)


def grab_virtual_screen() -> tuple[Image.Image, int, int]:
    """Screenshot of all monitors together. Returns (image, left, top) of the virtual desktop."""
    with mss.mss() as sct:
        mon = sct.monitors[0]  # the union of all monitors
        shot = sct.grab(mon)
        return Image.frombytes("RGB", shot.size, shot.rgb), mon["left"], mon["top"]


class _MONITORINFO(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT),
                ("rcWork", wintypes.RECT), ("dwFlags", wintypes.DWORD)]


def work_area_at(x: int, y: int) -> tuple[int, int, int, int]:
    """(left, top, right, bottom) of the usable area (without taskbar) of the monitor containing x, y."""
    user32 = ctypes.windll.user32
    user32.MonitorFromPoint.restype = wintypes.HMONITOR
    user32.MonitorFromPoint.argtypes = [wintypes.POINT, wintypes.DWORD]
    hmon = user32.MonitorFromPoint(wintypes.POINT(int(x), int(y)), 2)  # MONITOR_DEFAULTTONEAREST
    info = _MONITORINFO(cbSize=ctypes.sizeof(_MONITORINFO))
    if not user32.GetMonitorInfoW(hmon, ctypes.byref(info)):
        return 0, 0, user32.GetSystemMetrics(0), user32.GetSystemMetrics(1)
    r = info.rcWork
    return r.left, r.top, r.right, r.bottom


def prepare_for_ocr(img: Image.Image, upscale: float = 2, max_dim: int = 10000) -> tuple[Image.Image, float]:
    """Grayscale + enlarge, which helps OCR with small or stylised game fonts.

    Returns the processed image and the scale factor actually used, so word
    positions can be mapped back to the original screenshot.
    """
    scale = min(upscale, max_dim / max(img.width, img.height))  # never exceed the OCR size limit
    gray = ImageOps.grayscale(img)
    gray = ImageOps.autocontrast(gray)
    if scale != 1:
        gray = gray.resize((round(img.width * scale), round(img.height * scale)), Image.LANCZOS)
    return gray.convert("RGB"), scale
