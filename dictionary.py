"""Word definitions from free dictionaries (no key): Free Dictionary API, then Wiktionary."""
import html
import re
from dataclasses import dataclass, field
from urllib.parse import quote

import requests

TIMEOUT = 6
HEADERS = {"User-Agent": "LoreLens/1.0 (https://github.com/martinBogdanovSpace/lore-lens)"}
# "plural of heretic", "simple past tense and past participle of guide" -> look up the base word
FORM_OF = re.compile(r"^(?:[\w-]+\s+){0,6}of\s+([\w'-]+)\.?$", re.I)


@dataclass
class Entry:
    word: str
    part_of_speech: str = ""
    definition: str = ""
    example: str = ""
    synonyms: list[str] = field(default_factory=list)
    source: str = ""


class DictionaryUnavailable(Exception):
    """Every dictionary failed with a network/server error (not just 'word not found')."""


def _clean(text: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", "", text or "")).strip()


def _free_dictionary(word: str) -> Entry | None:
    r = requests.get(f"https://api.dictionaryapi.dev/api/v2/entries/en/{quote(word)}",
                     timeout=TIMEOUT, headers=HEADERS)
    if r.status_code == 404:
        return None
    r.raise_for_status()
    for item in r.json():
        for meaning in item.get("meanings", []):
            for d in meaning.get("definitions", []):
                if d.get("definition"):
                    synonyms = list(dict.fromkeys((d.get("synonyms") or []) + (meaning.get("synonyms") or [])))
                    return Entry(item.get("word", word), meaning.get("partOfSpeech", ""), d["definition"],
                                 d.get("example", ""), synonyms[:5], "Free Dictionary API")
    return None


def _wiktionary(word: str, lang: str) -> Entry | None:
    r = requests.get(f"https://en.wiktionary.org/api/rest_v1/page/definition/{quote(word)}",
                     timeout=TIMEOUT, headers=HEADERS)
    if r.status_code == 404:
        return None
    r.raise_for_status()
    for section in r.json().get(lang, []):
        for d in section.get("definitions", []):
            definition = _clean(d.get("definition", ""))
            if not definition:
                continue
            examples = [_clean(e if isinstance(e, str) else e.get("example", "")) for e in d.get("examples") or []]
            examples = [e for e in examples if e]
            return Entry(word, section.get("partOfSpeech", "").lower(), definition,
                         examples[0] if examples else "", [], "Wiktionary")
    return None


def _lookup_word(word: str, lang: str) -> tuple[Entry | None, bool]:
    """(entry, had_network_error) for one exact spelling."""
    failed = False
    sources = [_free_dictionary] if lang == "en" else []
    for source in sources + [lambda w: _wiktionary(w, lang)]:
        try:
            entry = source(word)
        except (requests.RequestException, ValueError):
            failed = True
            continue
        if entry:
            return entry, failed
    return None, failed


def lookup(word: str, lang: str = "en") -> Entry | None:
    """Definition of a word (lang = dictionary language code, e.g. 'en', 'bg'). None if unknown."""
    any_ok = False
    for spelling in dict.fromkeys([word, word.lower()]):
        entry, failed = _lookup_word(spelling, lang)
        any_ok |= not failed
        if entry:
            match = FORM_OF.match(entry.definition)
            if match and match.group(1).lower() != spelling.lower():
                base, _ = _lookup_word(match.group(1), lang)
                if base:
                    return base
            return entry
    if not any_ok:
        raise DictionaryUnavailable("dictionary services unreachable")
    return None
