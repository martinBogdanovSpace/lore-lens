"""Phase 1 test: screenshot/image -> OCR -> Gemini explanation, printed to the console.

Examples:
  python test_pipeline.py --image dialog.png --word Warp
  python test_pipeline.py --region 100 800 1200 200 --word Navigator
  python test_pipeline.py --text "The Navigator guided us through the Warp." --word Warp
  python test_pipeline.py --image dialog.png            (OCR only, no API call)
"""
import argparse
import sys
import time

from PIL import Image

from capture import enable_dpi_awareness, grab_region
from settings import get_api_key, get_game_context, load_config


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")  # so Bulgarian prints correctly in the console
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    src = p.add_mutually_exclusive_group(required=True)
    src.add_argument("--image", help="image file to read text from")
    src.add_argument("--region", nargs=4, type=int, metavar=("LEFT", "TOP", "WIDTH", "HEIGHT"),
                     help="screen area to capture")
    src.add_argument("--text", help="skip OCR and use this sentence")
    p.add_argument("--word", help="word or phrase to explain (omit for OCR only)")
    p.add_argument("--model", help="override the model from config.json")
    args = p.parse_args()

    config = load_config()

    if args.text:
        sentence = args.text
    else:
        from ocr import recognize
        if args.image:
            img = Image.open(args.image)
        else:
            enable_dpi_awareness()
            img = grab_region(*args.region)
        t = time.perf_counter()
        result = recognize(img, config.get("ocr", {}).get("upscale", 2), config.get("source_language", "en-US"))
        print(f"--- OCR ({time.perf_counter() - t:.2f}s, {len(result.words)} words) ---")
        print(result.text or "(no text found)")
        sentence = " ".join(result.text.split())

    if not args.word:
        return 0

    from explain import ExplainError, Explainer
    try:
        api_key = get_api_key(config)
    except RuntimeError as err:
        print(f"\nERROR: {err}")
        return 1
    from ocr import language_name
    explainer = Explainer(api_key, config.get("explanation_language", "Bulgarian"),
                          language_name(config.get("source_language", "en-US")))
    model = args.model or config["models"][0]
    t = time.perf_counter()
    try:
        e = explainer.explain(args.word, sentence, get_game_context(config), model)
    except ExplainError as err:
        print(f"\nERROR ({'quota exceeded' if err.is_quota else err.status}): {err}")
        return 1
    print(f"\n--- Explanation ({time.perf_counter() - t:.2f}s, {e.source}) ---")
    print(f"Word:        {e.word}")
    print(f"Translation: {e.translation}")
    print(f"Meaning:     {e.meaning}")
    if e.lore:
        print(f"In the game: {e.lore}")
    print(f"Example:     {e.example}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
