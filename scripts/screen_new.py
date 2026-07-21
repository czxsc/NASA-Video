"""Thumbnail contact sheets for screenable candidates NOT covered by the first
visual screening round (new crawl finds + items whose bucket changed after the
scorer fixes). Writes cache/newsheets/nsheet_NN.jpg + nsheet_map.json with
indices starting at 1000 to avoid collision with round 1."""

import json
import re
import time
from pathlib import Path

import requests
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "cache"
THUMBS = CACHE / "thumbs"
NSHEETS = CACHE / "newsheets"
NSHEETS.mkdir(exist_ok=True)

SCREEN_BUCKETS = {"pass", "pass_borderline", "review", "review_rights"}
TILE_W, TILE_H, COLS, ROWS = 320, 200, 6, 6

recs = [json.loads(l) for l in (CACHE / "scored.jsonl").open(encoding="utf-8")]
done = {v["nasa_id"] for v in json.loads(
    (CACHE / "sheets" / "sheet_map.json").read_text(encoding="utf-8")).values()}
todo = [r for r in recs
        if r["signals"]["text_bucket"] in SCREEN_BUCKETS and r["nasa_id"] not in done]
todo.sort(key=lambda r: -r["signals"]["text_score"])
print(f"{len(todo)} new screenables")

session = requests.Session()
session.headers["User-Agent"] = "earth-overhead-dataset-research-crawler"

try:
    font = ImageFont.truetype("arial.ttf", 24)
    small = ImageFont.truetype("arial.ttf", 13)
except OSError:
    font = small = ImageFont.load_default()

index_map = {}
idx = 1000
tiles, sheet_no, sheet = 0, 0, None
for r in todo:
    url = r.get("preview_url")
    p = THUMBS / (re.sub(r"[^A-Za-z0-9_.-]", "_", r["nasa_id"]) + ".jpg")
    if url and not p.exists():
        try:
            resp = session.get(url, timeout=30)
            if resp.status_code == 200:
                p.write_bytes(resp.content)
        except requests.RequestException:
            pass
        time.sleep(0.15)
    if not p.exists():
        continue
    try:
        im = Image.open(p).convert("RGB")
    except OSError:
        continue
    im.thumbnail((TILE_W, TILE_H - 20))
    tile = Image.new("RGB", (TILE_W, TILE_H), (25, 25, 25))
    tile.paste(im, ((TILE_W - im.width) // 2, 0))
    d = ImageDraw.Draw(tile)
    d.rectangle([0, 0, 24 + 15 * len(str(idx)), 30], fill=(0, 0, 0))
    d.text((6, 2), str(idx), fill=(255, 220, 0), font=font)
    d.rectangle([0, TILE_H - 20, TILE_W, TILE_H], fill=(0, 0, 0))
    d.text((4, TILE_H - 18), r["title"][:44], fill=(200, 200, 200), font=small)

    if tiles == 0:
        sheet = Image.new("RGB", (COLS * TILE_W, ROWS * TILE_H), (25, 25, 25))
    sheet.paste(tile, ((tiles % COLS) * TILE_W, (tiles // COLS) * TILE_H))
    index_map[idx] = {"nasa_id": r["nasa_id"], "title": r["title"][:100],
                      "bucket": r["signals"]["text_bucket"],
                      "text_score": r["signals"]["text_score"]}
    idx += 1
    tiles += 1
    if tiles == COLS * ROWS:
        sheet.save(NSHEETS / f"nsheet_{sheet_no:02d}.jpg", quality=88)
        sheet_no += 1
        tiles = 0
if tiles:
    sheet.save(NSHEETS / f"nsheet_{sheet_no:02d}.jpg", quality=88)
    sheet_no += 1
(NSHEETS / "nsheet_map.json").write_text(
    json.dumps(index_map, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"{sheet_no} sheets, {idx - 1000} tiles")
