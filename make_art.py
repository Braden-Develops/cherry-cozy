"""Copy each story's illustration from cherry-bedtime into art/<key>.jpg (1280 px wide) for the story cards.

Usage: python make_art.py      (needs Pillow, e.g. E:\\gogmagog-accel\\venv\\Scripts\\python.exe)
Source paths are site.json "art", relative to C:\\Users\\Braden\\cherry-bedtime\\art. Empty = no illustration.
"""
import json
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).parent
SRC = Path(r"C:\Users\Braden\cherry-bedtime\art")

site = json.loads((ROOT / "site.json").read_text(encoding="utf-8"))
(ROOT / "art").mkdir(exist_ok=True)
for s in site["stories"]:
    if not s.get("art"):
        continue
    im = Image.open(SRC / s["art"]).convert("RGB")
    im.thumbnail((1280, 1280), Image.LANCZOS)
    im.save(ROOT / "art" / f"{s['key']}.jpg", quality=84, optimize=True, progressive=True)
    print(s["key"], im.size)
