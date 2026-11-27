"""Languages the explanation can be written in, with Google Translate codes for basic mode."""

EXPLANATION_LANGUAGES = {
    "Arabic": "ar", "Bulgarian": "bg", "Chinese (Simplified)": "zh-CN", "Croatian": "hr", "Czech": "cs",
    "Danish": "da", "Dutch": "nl", "English": "en", "Finnish": "fi", "French": "fr", "German": "de",
    "Greek": "el", "Hindi": "hi", "Hungarian": "hu", "Indonesian": "id", "Italian": "it", "Japanese": "ja",
    "Korean": "ko", "Norwegian": "no", "Polish": "pl", "Portuguese": "pt", "Romanian": "ro", "Russian": "ru",
    "Serbian": "sr", "Slovak": "sk", "Spanish": "es", "Swedish": "sv", "Turkish": "tr", "Ukrainian": "uk",
    "Vietnamese": "vi",
}


def translate_code(language_name: str) -> str:
    """Google Translate code for an explanation language name ('Bulgarian' -> 'bg')."""
    return EXPLANATION_LANGUAGES.get(language_name, "en")


def ocr_tag_to_translate_code(tag: str) -> str:
    """Windows OCR language tag -> Google Translate code ('en-US' -> 'en', 'zh-Hans-CN' -> 'zh-CN')."""
    tag = tag.lower()
    if tag.startswith("zh"):
        return "zh-TW" if ("hant" in tag or tag.endswith("-tw") or tag.endswith("-hk")) else "zh-CN"
    return tag.split("-")[0]
