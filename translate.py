"""Free translation without a key: Google Translate's public endpoint, MyMemory as backup.

Google's endpoint is unofficial and rate-limits heavy use (HTTP 429). When that happens we skip it
for a while and use MyMemory directly, instead of waiting for a refusal on every lookup.
"""
import logging
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import requests

TIMEOUT = 6
GOOGLE_COOLDOWN = 10 * 60  # seconds to skip Google after it rate-limits us
log = logging.getLogger(__name__)

_session = requests.Session()  # keeps connections open: much faster for repeated lookups
_session.headers["User-Agent"] = "LoreLens/1.0 (https://github.com/martinBogdanovSpace/lore-lens)"
_google_blocked_until = 0.0
_lock = threading.Lock()


def _google(text: str, target: str, source: str) -> str:
    r = _session.get("https://translate.googleapis.com/translate_a/single",
                     params={"client": "gtx", "sl": source, "tl": target, "dt": "t", "q": text}, timeout=TIMEOUT)
    r.raise_for_status()
    return "".join(part[0] for part in r.json()[0] if part and part[0])


def _mymemory(text: str, target: str, source: str) -> str:
    r = _session.get("https://api.mymemory.translated.net/get",
                     params={"q": text, "langpair": f"{source if source != 'auto' else 'en'}|{target}"},
                     timeout=TIMEOUT)
    r.raise_for_status()
    data = r.json()
    if int(data.get("responseStatus", 200)) != 200:
        raise requests.RequestException(data.get("responseDetails", "MyMemory error"))
    return data["responseData"]["translatedText"]


def translate(text: str, target: str, source: str = "auto") -> str:
    global _google_blocked_until
    if time.time() >= _google_blocked_until:
        try:
            return _google(text, target, source).strip()
        except requests.HTTPError as e:
            if e.response is not None and e.response.status_code == 429:
                with _lock:
                    _google_blocked_until = time.time() + GOOGLE_COOLDOWN
                log.warning("Google Translate rate-limited us; using MyMemory for %d min", GOOGLE_COOLDOWN // 60)
        except (requests.RequestException, ValueError, IndexError, TypeError) as e:
            log.warning("Google Translate failed: %s", e)
    return _mymemory(text, target, source).strip()


def translate_lines(lines: list[str], target: str, source: str = "auto") -> list[str]:
    """Translates several short texts: one joined request via Google, else all lines in parallel."""
    if not lines:
        return []
    if len(lines) > 1 and time.time() >= _google_blocked_until:
        try:
            parts = _google("\n".join(lines), target, source).split("\n")
            if len(parts) == len(lines):
                return [p.strip() for p in parts]
        except (requests.RequestException, ValueError, IndexError, TypeError):
            pass  # translate() below handles the 429 cooldown and the fallback
    with ThreadPoolExecutor(max_workers=len(lines)) as pool:
        return list(pool.map(lambda line: translate(line, target, source), lines))
