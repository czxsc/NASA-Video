"""Spot-check the Part 2 deliverable files."""
import csv
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent

vids = [json.loads(l) for l in (ROOT / "metadata" / "downloaded_videos.jsonl").open(encoding="utf-8")]
print(f"downloaded_videos.jsonl: {len(vids)} records")
r = vids[0]
for k in ("video_id", "video_title", "official_description", "reconstructed_narration",
          "narration_source", "caption_status", "duration_sec", "resolution_original",
          "resolution_processed", "fps", "audio_present", "sha256_720p",
          "asset_downloaded_path", "processed_720p_path", "transcript_path",
          "credit", "rights_notice", "download_date"):
    print(f"  {k}: {str(r.get(k))[:110]}")

missing = [v["media_id"] for v in vids
           if not all(v.get(k) for k in ("video_id", "video_title",
                                         "official_description", "reconstructed_narration"))]
print("records missing required fields:", missing or "none")
cap = sum(1 for v in vids if v["caption_status"] == "official_caption")
print(f"official_caption narrations: {cap}/{len(vids)}")
files_ok = all((ROOT / v["processed_720p_path"]).exists() and
               (ROOT / v["asset_downloaded_path"]).exists() for v in vids)
print("all referenced files exist:", files_ok)

all_j = [json.loads(l) for l in (ROOT / "metadata" / "downloaded_all.jsonl").open(encoding="utf-8")]
print(f"downloaded_all.jsonl: {len(all_j)}; downloaded_images.jsonl bytes:",
      (ROOT / "metadata" / "downloaded_images.jsonl").stat().st_size)
rows = list(csv.reader((ROOT / "metadata" / "manual_review_all.csv").open(encoding="utf-8")))
print(f"manual_review_all.csv: {len(rows)-1} rows")
rows = list(csv.reader((ROOT / "metadata_validation_report.csv").open(encoding="utf-8")))
print(f"metadata_validation_report.csv: {len(rows)-1} rows; all PASS:",
      all(r[-1] == "PASS" for r in rows[1:]))
for fn in ("download_report.md", "file_structure_check.md", "folder_tree.txt",
           "folder_tree.png", "sample_videos_preview.png"):
    print(f"{fn}: {'EXISTS' if (ROOT / fn).exists() else 'MISSING'}")
