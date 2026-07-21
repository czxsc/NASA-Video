"""Stage 3: Download preview thumbnails for shortlisted candidates and build
indexed contact sheets for visual screening.

Reads  cache/scored.jsonl (buckets pass / pass_borderline / review / review_rights)
Writes cache/thumbs/{safe_id}.jpg
       cache/sheets/sheet_NN.jpg      (6x6 grid, each tile numbered)
       cache/sheets/sheet_map.json    (global index -> nasa_id, title, bucket)
"""

import json
import re
import time
from pathlib import Path

import requests
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "cache"
THUMBS = CACHE / "thumbs"
SHEETS = CACHE / "sheets"
THUMBS.mkdir(exist_ok=True)
SHEETS.mkdir(exist_ok=True)

SCREEN_BUCKETS = {"pass", "pass_borderline", "review", "review_rights"}
TILE_W, TILE_H = 320, 180
COLS, ROWS = 6, 6


def safe_name(nasa_id: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]", "_", nasa_id)


def fetch_thumb(session: requests.Session, url: str, dest: Path) -> bool:
    if dest.exists() and dest.stat().st_size > 0:
        return True
    try:
        r = session.get(url, timeout=30)
        if r.status_code == 200 and r.content:
            dest.write_bytes(r.content)
            return True
    except requests.RequestException:
        pass
    return False


def main() -> None:
    recs = [json.loads(l) for l in (CACHE / "scored.jsonl").open(encoding="utf-8")]
    shortlist = [r for r in recs if r["signals"]["text_bucket"] in SCREEN_BUCKETS]
    shortlist.sort(key=lambda r: (r["signals"]["text_bucket"], -r["signals"]["text_score"]))

    session = requests.Session()
    session.headers["User-Agent"] = "earth-overhead-dataset-research-crawler"

    ok, missing = 0, []
    for r in shortlist:
        url = r.get("preview_url")
        if not url:
            missing.append(r["nasa_id"])
            continue
        if fetch_thumb(session, url, THUMBS / (safe_name(r["nasa_id"]) + ".jpg")):
            ok += 1
        else:
            missing.append(r["nasa_id"])
        time.sleep(0.15)
    print(f"thumbnails: {ok} fetched, {len(missing)} missing")

    try:
        font = ImageFont.truetype("arial.ttf", 26)
    except OSError:
        font = ImageFont.load_default()

    index_map = {}
    sheet_no = 0
    idx = 0
    tiles_on_sheet = 0
    sheet = None

    def new_sheet():
        return Image.new("RGB", (COLS * TILE_W, ROWS * TILE_H), (25, 25, 25))

    def flush(sheet_img, n):
        if sheet_img is not None and tiles_on_sheet > 0:
            sheet_img.save(SHEETS / f"sheet_{n:02d}.jpg", quality=88)

    for r in shortlist:
        p = THUMBS / (safe_name(r["nasa_id"]) + ".jpg")
        if not p.exists() or p.stat().st_size == 0:
            continue
        try:
            im = Image.open(p).convert("RGB")
        except OSError:
            continue
        im.thumbnail((TILE_W, TILE_H))
        tile = Image.new("RGB", (TILE_W, TILE_H), (25, 25, 25))
        tile.paste(im, ((TILE_W - im.width) // 2, (TILE_H - im.height) // 2))
        d = ImageDraw.Draw(tile)
        label = str(idx)
        d.rectangle([0, 0, 24 + 16 * len(label), 34], fill=(0, 0, 0))
        d.text((8, 4), label, fill=(255, 220, 0), font=font)

        if tiles_on_sheet == 0:
            sheet = new_sheet()
        col, row = tiles_on_sheet % COLS, tiles_on_sheet // COLS
        sheet.paste(tile, (col * TILE_W, row * TILE_H))
        index_map[idx] = {
            "nasa_id": r["nasa_id"],
            "title": r["title"][:100],
            "bucket": r["signals"]["text_bucket"],
            "text_score": r["signals"]["text_score"],
            "sheet": sheet_no,
        }
        idx += 1
        tiles_on_sheet += 1
        if tiles_on_sheet == COLS * ROWS:
            flush(sheet, sheet_no)
            sheet_no += 1
            tiles_on_sheet = 0

    flush(sheet, sheet_no)
    (SHEETS / "sheet_map.json").write_text(
        json.dumps(index_map, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    n_sheets = sheet_no + (1 if tiles_on_sheet else 0)
    print(f"contact sheets: {n_sheets} sheets, {idx} tiles -> {SHEETS}")
    if missing:
        print("no-thumbnail ids:", missing[:20])


if __name__ == "__main__":
    main()
