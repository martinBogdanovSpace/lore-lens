"""Basic mode without AI: free dictionary definition + Google Translate.

Used only when every AI model is over its limit, there's no API key, or the AI is unreachable.
"""
from urllib.parse import quote

import requests

from explain import Explanation

TIMEOUT = 6


def translate(text: str, target: str, source: str = "auto") -> str:
    r = requests.get(
        "https://translate.googleapis.com/translate_a/single",
        params={"client": "gtx", "sl": source, "tl": target, "dt": "t", "q": text},
        timeout=TIMEOUT,
    )
    r.raise_for_status()
    return "".join(part[0] for part in r.json()[0] if part and part[0]).strip()


def define(word: str) -> tuple[str, str]:
    """(definition, example) in English, or empty strings if the dictionary doesn't know the word."""
    r = requests.get(f"https://api.dictionaryapi.dev/api/v2/entries/en/{quote(word)}", timeout=TIMEOUT)
    if r.status_code == 404:
        return "", ""
    r.raise_for_status()
    for meaning in r.json()[0].get("meanings", []):
        for d in meaning.get("definitions", []):
            if d.get("definition"):
                return d["definition"], d.get("example", "")
    return "", ""


def basic_explain(word: str, sentence: str, target: str, source: str = "en", note: str = "") -> Explanation:
    translation = translate(word, target, source)
    definition, example = "", ""
    if source == "en":  # the free dictionary only covers English
        try:
            definition, example = define(word)
        except requests.RequestException:
            pass
    meaning = translate(definition, target, "en") if definition else ""
    if sentence and sentence.strip().lower() != word.strip().lower():
        whole = translate(sentence, target, source)
        meaning = f"{meaning}\n\n» {whole}" if meaning else f"» {whole}"
    return Explanation(word=word, translation=translation, meaning=meaning, lore="",
                       example=example, source="basic", note=note)
