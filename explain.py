"""Asks Gemini to explain a word in the context of its sentence and the game."""
import json
import re
from dataclasses import dataclass

from google import genai
from google.genai import errors, types

SYSTEM_PROMPT = """You help a native {language} speaker who is learning {source} understand words while playing a video game.
You get the game context, the sentence the word appeared in, and the word or phrase to explain.
The sentence was read from the screen with OCR, so it may contain small recognition mistakes; silently correct obvious ones.

Write every field in {language}, except "word" and "example", which are in {source}.
- word: the word or phrase in its dictionary form.
- translation: the best {language} translation for THIS sentence.
- meaning: 1-2 simple sentences explaining what the word means in this sentence.
- lore: if the word has a special meaning in the game's setting, explain it in 2-3 sentences; otherwise an empty string.
- example: one short, simple English sentence using the word with the same meaning.

Game context: {context}"""

FIELDS = ("word", "translation", "meaning", "lore", "example")
RESPONSE_SCHEMA = {
    "type": "object",
    "properties": {name: {"type": "string"} for name in FIELDS},
    "required": list(FIELDS),
}


@dataclass
class Explanation:
    word: str
    translation: str
    meaning: str
    lore: str
    example: str
    source: str  # model name, "cache" or "basic"
    note: str = ""  # extra status shown in the popup footer

    def as_cache_entry(self) -> dict:
        return {name: getattr(self, name) for name in FIELDS} | {"model": self.source}


class ExplainError(Exception):
    def __init__(self, message: str, status: int | None = None,
                 is_daily: bool = False, retry_after: float | None = None):
        super().__init__(message)
        self.status = status  # HTTP status, e.g. 429 = quota exceeded
        self.is_daily = is_daily  # the daily (not per-minute) limit was hit
        self.retry_after = retry_after  # seconds Google asked us to wait

    @property
    def is_quota(self) -> bool:
        return self.status == 429


def _quota_details(err: errors.APIError) -> tuple[bool, float | None]:
    """From Google's error body: was it the daily limit, and how long to wait."""
    body = err.details if isinstance(err.details, dict) else {}
    items = body.get("error", body).get("details", []) or []
    is_daily, retry_after = False, None
    for item in items:
        kind = item.get("@type", "")
        if kind.endswith("RetryInfo"):
            match = re.match(r"([\d.]+)s", str(item.get("retryDelay", "")))
            if match:
                retry_after = float(match.group(1))
        elif kind.endswith("QuotaFailure"):
            for v in item.get("violations", []):
                if "perday" in (v.get("quotaId", "") + v.get("quotaMetric", "")).lower():
                    is_daily = True
    if not is_daily and "perday" in str(err).lower():
        is_daily = True
    return is_daily, retry_after


class Explainer:
    def __init__(self, api_key: str, language: str = "Bulgarian", source: str = "English"):
        self.client = genai.Client(api_key=api_key)
        self.language = language  # language of the explanation
        self.source = source  # language of the text on screen

    def explain(self, word: str, sentence: str, context: str, model: str) -> Explanation:
        config = types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT.format(
                language=self.language, source=self.source,
                context=context or "General text, no specific game.",
            ),
            response_mime_type="application/json",
            response_json_schema=RESPONSE_SCHEMA,
            temperature=0.3,
        )
        prompt = f"Sentence: {sentence}\nWord to explain: {word}"
        try:
            response = self.client.models.generate_content(model=model, contents=prompt, config=config)
        except errors.APIError as e:
            is_daily, retry_after = _quota_details(e) if e.code == 429 else (False, None)
            raise ExplainError(f"{model}: {e.message or e}", e.code, is_daily, retry_after) from e

        try:
            data = json.loads(response.text)
        except (TypeError, json.JSONDecodeError) as e:
            raise ExplainError(f"{model} returned an unreadable answer: {response.text!r}") from e
        return Explanation(**{k: str(data.get(k, "")).strip() for k in FIELDS}, source=model)
