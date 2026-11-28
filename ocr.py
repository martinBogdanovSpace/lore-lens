"""Text recognition with the OCR engine built into Windows (offline, free)."""
import asyncio
import re
from dataclasses import dataclass
from statistics import median

from PIL import Image
from winrt.windows.globalization import Language
from winrt.windows.graphics.imaging import BitmapAlphaMode, BitmapPixelFormat, SoftwareBitmap
from winrt.windows.media.ocr import OcrEngine
from winrt.windows.storage.streams import DataWriter

from capture import prepare_for_ocr

SMALL_TEXT_PX = 14  # median word height below this (720p-size text) gets a second, sharper pass
SMALL_TEXT_UPSCALE = 3
# An apostrophe in small text is often read as a dot or bullet: Inquisition•s -> Inquisition's
_BAD_APOSTROPHE = re.compile(r"(?<=[A-Za-z])[•·∙‧´’‘]+(?=[A-Za-z])")


@dataclass
class OcrWord:
    text: str
    x: float  # position/size in the ORIGINAL screenshot's pixels
    y: float
    width: float
    height: float
    line: int  # index of the line the word belongs to


@dataclass
class OcrResult:
    text: str  # full recognised text, lines joined by newlines
    words: list[OcrWord]


def _make_engine() -> OcrEngine:
    """English OCR: en-US if installed, otherwise another English variant (en-GB, en-AU…)."""
    for lang in [Language("en-US"), *OcrEngine.available_recognizer_languages]:
        if lang.language_tag.lower().startswith("en") and OcrEngine.is_language_supported(lang):
            return OcrEngine.try_create_from_language(lang)
    raise RuntimeError("English text recognition is not installed in Windows. Add English in "
                       "Settings > Time & language > Language & region.")


def _to_software_bitmap(img: Image.Image) -> SoftwareBitmap:
    rgba = img.convert("RGBA")
    r, g, b, a = rgba.split()
    bgra = Image.merge("RGBA", (b, g, r, a)).tobytes()  # Windows wants BGRA byte order
    writer = DataWriter()
    writer.write_bytes(bgra)
    return SoftwareBitmap.create_copy_from_buffer(
        writer.detach_buffer(), BitmapPixelFormat.BGRA8, img.width, img.height, BitmapAlphaMode.PREMULTIPLIED
    )


async def _recognize_async(img: Image.Image, upscale: float) -> OcrResult:
    engine = _make_engine()
    prepared, scale = prepare_for_ocr(img, upscale, OcrEngine.max_image_dimension)
    result = await engine.recognize_async(_to_software_bitmap(prepared))

    words: list[OcrWord] = []
    lines: list[str] = []
    for i, line in enumerate(result.lines):
        lines.append(_BAD_APOSTROPHE.sub("'", line.text))
        for w in line.words:
            r = w.bounding_rect
            words.append(OcrWord(_BAD_APOSTROPHE.sub("'", w.text),
                                 r.x / scale, r.y / scale, r.width / scale, r.height / scale, i))
    return OcrResult("\n".join(lines), words)


def recognize(img: Image.Image, upscale: float = 2) -> OcrResult:
    result = asyncio.run(_recognize_async(img, upscale))
    # Small text (low resolutions) reads better enlarged more; only costs a second pass when needed.
    if result.words and upscale < SMALL_TEXT_UPSCALE and median(w.height for w in result.words) < SMALL_TEXT_PX:
        sharper = asyncio.run(_recognize_async(img, SMALL_TEXT_UPSCALE))
        if sharper.words:
            result = sharper
    return result
