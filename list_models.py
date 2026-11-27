"""Lists the Gemini models your API key can use, to pick names for config.json."""
import sys

from google import genai

from settings import get_api_key, load_config

sys.stdout.reconfigure(encoding="utf-8")
client = genai.Client(api_key=get_api_key(load_config()))
for m in client.models.list():
    actions = getattr(m, "supported_actions", None) or []
    if "generateContent" in actions:
        print(f"{m.name.removeprefix('models/'):45} {m.display_name}")
