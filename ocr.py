"""Text recognition with the OCR engine built into Windows (offline, free)."""
import asyncio
from dataclasses import dataclass

from PIL import Image
from winrt.windows.globalization import Language
from winrt.windows.graphics.imaging import BitmapAlphaMode, BitmapPixelFormat, SoftwareBitmap
from winrt.windows.media.ocr import OcrEngine
from winrt.windows.storage.streams import DataWriter

from capture import prepare_for_ocr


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


def available_languages() -> list[tuple[str, str]]:
    """(tag, display name) of every OCR language installed in Windows, e.g. ('en-US', 'English (United States)')."""
    return [(lang.language_tag, lang.display_name) for lang in OcrEngine.available_recognizer_languages]


def language_name(tag: str) -> str:
    try:
        return Language(tag).display_name
    except Exception:  # noqa: BLE001
        return tag


def _make_engine(tag: str) -> OcrEngine:
    lang = Language(tag)
    if not OcrEngine.is_language_supported(lang):
        raise RuntimeError(
            f"Windows OCR for '{tag}' is not installed. Add the language in "
            "Settings > Time & language > Language & region."
        )
    return OcrEngine.try_create_from_language(lang)


def _to_software_bitmap(img: Image.Image) -> SoftwareBitmap:
    rgba = img.convert("RGBA")
    r, g, b, a = rgba.split()
    bgra = Image.merge("RGBA", (b, g, r, a)).tobytes()  # Windows wants BGRA byte order
    writer = DataWriter()
    writer.write_bytes(bgra)
    return SoftwareBitmap.create_copy_from_buffer(
        writer.detach_buffer(), BitmapPixelFormat.BGRA8, img.width, img.height, BitmapAlphaMode.PREMULTIPLIED
    )


async def _recognize_async(img: Image.Image, upscale: float, tag: str) -> OcrResult:
    engine = _make_engine(tag)
    prepared, scale = prepare_for_ocr(img, upscale, OcrEngine.max_image_dimension)
    result = await engine.recognize_async(_to_software_bitmap(prepared))

    words: list[OcrWord] = []
    lines: list[str] = []
    for i, line in enumerate(result.lines):
        lines.append(line.text)
        for w in line.words:
            r = w.bounding_rect
            words.append(OcrWord(w.text, r.x / scale, r.y / scale, r.width / scale, r.height / scale, i))
    return OcrResult("\n".join(lines), words)


def recognize(img: Image.Image, upscale: float = 2, language: str = "en-US") -> OcrResult:
    return asyncio.run(_recognize_async(img, upscale, language))
