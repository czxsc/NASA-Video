"""Build tile-montage preview images for visual spot-checks.

Usage:
  python scripts/preview_montage.py candidates   -> candidates_preview.png
                                                     (top-scored download-bucket
                                                     candidates, from cached thumbnails)
  python scripts/preview_montage.py sample       -> sample_videos_preview.png
                                                     (middle frame of every
                                                     processed 720p sample video)
  python scripts/preview_montage.py              -> builds both
"""
import json
import re
import subprocess
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
COLS = 6
TILE_W, TILE_H = 320, 180


def build_candidates_preview() -> None:
    cands = [json.loads(l) for l in (ROOT / "metadata" / "candidates_all.jsonl").open(encoding="utf-8")]
    top = [c for c in cands if c["decision"] == "download"][:36]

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


def build_sample_preview() -> None:
    vids = [json.loads(l) for l in
            (ROOT / "metadata" / "downloaded_videos.jsonl").open(encoding="utf-8")]
    tmp = ROOT / "cache" / "sample_frames"
    tmp.mkdir(exist_ok=True)

    frames = []
    for v in vids:
        src = ROOT / v["processed_720p_path"]
        fp = tmp / (src.stem + ".jpg")
        if not fp.exists():
            subprocess.run(["ffmpeg", "-y", "-v", "error",
                            "-ss", f"{v['duration_sec'] / 2:.1f}", "-i", str(src),
                            "-frames:v", "1", "-vf", f"scale={TILE_W}:{TILE_H}", str(fp)],
                           capture_output=True)
        if fp.exists():
            frames.append(fp)

    rows = (len(frames) + COLS - 1) // COLS
    sheet = Image.new("RGB", (COLS * TILE_W, rows * TILE_H), (25, 25, 25))
    for i, fp in enumerate(frames):
        im = Image.open(fp).convert("RGB")
        sheet.paste(im, ((i % COLS) * TILE_W, (i // COLS) * TILE_H))
    out = ROOT / "sample_videos_preview.png"
    sheet.save(out)
    print(f"saved {out} ({len(frames)} frames)")


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "all"
    if mode in ("candidates", "all"):
        build_candidates_preview()
    if mode in ("sample", "all"):
        build_sample_preview()
