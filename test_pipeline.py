"""Console test without the UI: image/screen/text -> OCR -> dictionary + translation.

Examples:
  python test_pipeline.py --text "The heretic must burn." --word heretic
  python test_pipeline.py --image screenshot.png --word xenos
  python test_pipeline.py --region 100 800 1200 200          (OCR only)
"""
import argparse
import sys
import time

from PIL import Image

from capture import enable_dpi_awareness, grab_region
from settings import load_config


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    src = p.add_mutually_exclusive_group(required=True)
    src.add_argument("--image", help="image file to read text from")
    src.add_argument("--region", nargs=4, type=int, metavar=("LEFT", "TOP", "WIDTH", "HEIGHT"))
    src.add_argument("--text", help="skip OCR and use this sentence")
    p.add_argument("--word", help="word or phrase to look up (omit for OCR only)")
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
        result = recognize(img, config["ocr"]["upscale"], config["source_language"])
        print("--- OCR ---\n" + (result.text or "(no text found)"))
        sentence = " ".join(result.text.split())

    if not args.word:
        return 0
    from service import ExplainService
    service = ExplainService(lambda: config, lambda fn, *a: fn(*a))
    t = time.perf_counter()
    r = service.explain(args.word, sentence)
    print(f"\n--- Lookup ({time.perf_counter() - t:.2f}s, {r.source or 'not in dictionary'}) ---")
    print(f"Word:        {r.word} — {r.translation}  ({r.part_of_speech})")
    if r.found:
        print(f"Meaning:     {r.meaning}\n             {r.meaning_original}")
        if r.example:
            print(f"Example:     {r.example}")
        if r.synonyms:
            print(f"Synonyms:    {', '.join(r.synonyms)}")
    if r.sentence_translation:
        print(f"Sentence:    {r.sentence_translation}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
