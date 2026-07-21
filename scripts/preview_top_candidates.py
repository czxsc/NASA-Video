"""Build a preview montage of the top-scored download-bucket candidates
(visual analogue of the teammates' example screenshots)."""
import json
import re
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
cands = [json.loads(l) for l in (ROOT / "metadata" / "candidates_all.jsonl").open(encoding="utf-8")]
top = [c for c in cands if c["decision"] == "download"][:36]

TILE_W, TILE_H, COLS = 320, 180, 6
sheet = Image.new("RGB", (COLS * TILE_W, ((len(top) + COLS - 1) // COLS) * TILE_H), (25, 25, 25))
for i, c in enumerate(top):
    p = ROOT / "cache" / "thumbs" / (re.sub(r"[^A-Za-z0-9_.-]", "_", c["official_id"]) + ".jpg")
    if not p.exists():
        continue
    im = Image.open(p).convert("RGB")
    im.thumbnail((TILE_W, TILE_H))
    sheet.paste(im, ((i % COLS) * TILE_W + (TILE_W - im.width) // 2,
                     (i // COLS) * TILE_H + (TILE_H - im.height) // 2))
out = ROOT / "candidates_preview.png"
sheet.save(out)
print(f"saved {out} ({len(top)} tiles)")
