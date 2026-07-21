"""Extract a middle frame from every processed 720p sample video and montage
them for the final similarity check against the example screenshots."""
import json
import subprocess
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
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
                        "-frames:v", "1", "-vf", "scale=320:180", str(fp)],
                       capture_output=True)
    if fp.exists():
        frames.append(fp)

COLS = 6
rows = (len(frames) + COLS - 1) // COLS
sheet = Image.new("RGB", (COLS * 320, rows * 180), (25, 25, 25))
for i, fp in enumerate(frames):
    im = Image.open(fp).convert("RGB")
    sheet.paste(im, ((i % COLS) * 320, (i // COLS) * 180))
out = ROOT / "sample_videos_preview.png"
sheet.save(out)
print(f"saved {out} ({len(frames)} frames)")
