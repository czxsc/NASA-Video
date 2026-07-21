"""Rebuild contact sheets containing only the current visual rejects, keeping
their ORIGINAL sheet_map indices, for a second-pass review against the plan's
(less strict) section 3.2 rules. Tiles carry the original index plus a short
title snippet to judge mixed documentary content."""
import json
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "cache"
SHEETS = CACHE / "resheets"
SHEETS.mkdir(exist_ok=True)

TILE_W, TILE_H, COLS, ROWS = 320, 200, 6, 6

sheet_map = json.loads((CACHE / "sheets" / "sheet_map.json").read_text(encoding="utf-8"))
verdicts = json.loads((CACHE / "visual_verdicts.json").read_text(encoding="utf-8"))
rejects = sorted(verdicts["reject"])

try:
    font = ImageFont.truetype("arial.ttf", 24)
    small = ImageFont.truetype("arial.ttf", 13)
except OSError:
    font = small = ImageFont.load_default()

sheet_no, tiles = 0, 0
sheet = None
for idx in rejects:
    info = sheet_map[str(idx)]
    p = CACHE / "thumbs" / (re.sub(r"[^A-Za-z0-9_.-]", "_", info["nasa_id"]) + ".jpg")
    if not p.exists():
        continue
    im = Image.open(p).convert("RGB")
    im.thumbnail((TILE_W, TILE_H - 20))
    tile = Image.new("RGB", (TILE_W, TILE_H), (25, 25, 25))
    tile.paste(im, ((TILE_W - im.width) // 2, 0))
    d = ImageDraw.Draw(tile)
    d.rectangle([0, 0, 22 + 15 * len(str(idx)), 30], fill=(0, 0, 0))
    d.text((6, 2), str(idx), fill=(255, 220, 0), font=font)
    d.rectangle([0, TILE_H - 20, TILE_W, TILE_H], fill=(0, 0, 0))
    d.text((4, TILE_H - 18), info["title"][:44], fill=(200, 200, 200), font=small)

    if tiles == 0:
        sheet = Image.new("RGB", (COLS * TILE_W, ROWS * TILE_H), (25, 25, 25))
    sheet.paste(tile, ((tiles % COLS) * TILE_W, (tiles // COLS) * TILE_H))
    tiles += 1
    if tiles == COLS * ROWS:
        sheet.save(SHEETS / f"resheet_{sheet_no:02d}.jpg", quality=88)
        sheet_no += 1
        tiles = 0
if tiles:
    sheet.save(SHEETS / f"resheet_{sheet_no:02d}.jpg", quality=88)
    sheet_no += 1
print(f"{sheet_no} re-review sheets for {len(rejects)} rejects -> {SHEETS}")
