"""Download the smallest MP4 variant for each frame_check item and extract 6
evenly spaced frames, montaged one row per video (row label = sheet index +
title snippet), 6 videos per output sheet.

Reads  cache/reconsider.json, cache/sheets/sheet_map.json, cache/scored.jsonl
Writes cache/framecheck/{idx}_{k}.jpg (frames), cache/framesheets/fsheet_NN.jpg
"""

import json
import re
import subprocess
import time
from pathlib import Path

import requests
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "cache"
VIDS = CACHE / "framecheck_vids"
FRAMES = CACHE / "framecheck"
FSHEETS = CACHE / "framesheets"
for p in (VIDS, FRAMES, FSHEETS):
    p.mkdir(exist_ok=True)

TILE_W, TILE_H, PER_ROW, ROWS = 320, 180, 6, 6
LABEL_H = 20

reconsider = json.loads((CACHE / "reconsider.json").read_text(encoding="utf-8"))
sheet_map = json.loads((CACHE / "sheets" / "sheet_map.json").read_text(encoding="utf-8"))
enriched = {json.loads(l)["nasa_id"]: json.loads(l)
            for l in (CACHE / "enriched.jsonl").open(encoding="utf-8")}

session = requests.Session()
session.headers["User-Agent"] = "earth-overhead-dataset-research-crawler"


def small_variant(nasa_id: str) -> str | None:
    rec = enriched.get(nasa_id)
    mp4s = []
    if rec and rec.get("asset"):
        mp4s = rec["asset"].get("all_mp4") or []
    if not mp4s:
        r = session.get(f"https://images-api.nasa.gov/asset/{nasa_id}", timeout=30)
        if r.status_code == 200:
            files = [it.get("href", "") for it in r.json().get("collection", {}).get("items", [])]
            mp4s = [f for f in files if f.lower().endswith(".mp4")]
    for pat in ("~mobile", "~small", "~preview", "~medium", "~large", "~orig"):
        for f in mp4s:
            if pat in f.lower():
                return f
    return mp4s[0] if mp4s else None


def grab_frames(idx: int, url: str) -> list[Path]:
    dest = VIDS / f"{idx}.mp4"
    if not dest.exists():
        with session.get(url, stream=True, timeout=120) as r:
            r.raise_for_status()
            with dest.open("wb") as f:
                for chunk in r.iter_content(1 << 20):
                    f.write(chunk)
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(dest)],
        capture_output=True, text=True)
    try:
        dur = float(probe.stdout.strip())
    except ValueError:
        return []
    out = []
    for k in range(6):
        t = dur * (k + 0.5) / 6
        fp = FRAMES / f"{idx}_{k}.jpg"
        if not fp.exists():
            subprocess.run(
                ["ffmpeg", "-y", "-v", "error", "-ss", f"{t:.2f}", "-i", str(dest),
                 "-frames:v", "1", "-vf", "scale=320:-2", str(fp)],
                capture_output=True)
        if fp.exists():
            out.append(fp)
    return out


def main() -> None:
    idxs = reconsider["frame_check"]
    try:
        small = ImageFont.truetype("arial.ttf", 14)
    except OSError:
        small = ImageFont.load_default()

    rows = []
    for idx in idxs:
        info = sheet_map[str(idx)]
        url = small_variant(info["nasa_id"])
        if not url:
            print(f"[{idx}] no mp4 variant!", flush=True)
            continue
        try:
            frames = grab_frames(idx, url)
        except Exception as e:
            print(f"[{idx}] failed: {e}", flush=True)
            continue
        rows.append((idx, info["title"], frames))
        print(f"[{idx}] {len(frames)} frames ({info['title'][:60]})", flush=True)
        time.sleep(0.2)

    sheet_no = 0
    for start in range(0, len(rows), ROWS):
        chunk = rows[start:start + ROWS]
        H = len(chunk) * (TILE_H + LABEL_H)
        sheet = Image.new("RGB", (PER_ROW * TILE_W, H), (25, 25, 25))
        d = ImageDraw.Draw(sheet)
        for r, (idx, title, frames) in enumerate(chunk):
            y = r * (TILE_H + LABEL_H)
            d.rectangle([0, y, PER_ROW * TILE_W, y + LABEL_H], fill=(0, 0, 0))
            d.text((4, y + 2), f"[{idx}] {title[:150]}", fill=(255, 220, 0), font=small)
            for k, fp in enumerate(frames):
                im = Image.open(fp).convert("RGB")
                im.thumbnail((TILE_W, TILE_H))
                sheet.paste(im, (k * TILE_W + (TILE_W - im.width) // 2, y + LABEL_H))
        sheet.save(FSHEETS / f"fsheet_{sheet_no:02d}.jpg", quality=85)
        sheet_no += 1
    print(f"{sheet_no} frame sheets -> {FSHEETS}")


if __name__ == "__main__":
    main()
