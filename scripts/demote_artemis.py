"""Demote the ARTEMIS magnetosphere video (heliophysics, not Earth observation)
from visual-ok to review, and drop it from the Part 2 sample selection.
Idempotent: verdict move is skipped if already done."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "cache"
NASA_ID = "GSFC_20130926_ARTEMIS_m11309_Reconnection"   # full id (sheet_map)
MEDIA_KEY = NASA_ID[:40]                                # media_id truncates to 40

sheet_map = json.loads((CACHE / "sheets" / "sheet_map.json").read_text(encoding="utf-8"))
idx = next(int(i) for i, v in sheet_map.items() if v["nasa_id"] == NASA_ID)
vv = json.loads((CACHE / "visual_verdicts.json").read_text(encoding="utf-8"))
rec = json.loads((CACHE / "reconsider.json").read_text(encoding="utf-8"))

moved = False
for src in (vv["ok"], rec["direct_admit"], rec["frame_admit"]):
    if idx in src:
        src.remove(idx)
        moved = True
if idx not in vv["review"]:
    vv["review"].append(idx)
    moved = True
(CACHE / "visual_verdicts.json").write_text(json.dumps(vv, indent=1), encoding="utf-8")
(CACHE / "reconsider.json").write_text(json.dumps(rec, indent=1), encoding="utf-8")
print(f"index {idx}: verdict now review (changed={moved})")

sel = json.loads((CACHE / "sample_selection.json").read_text(encoding="utf-8"))
before = len(sel["selection"])
removed = [s for s in sel["selection"] if MEDIA_KEY in s["media_id"]]
sel["selection"] = [s for s in sel["selection"] if MEDIA_KEY not in s["media_id"]]
(CACHE / "sample_selection.json").write_text(
    json.dumps(sel, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"selection: {before} -> {len(sel['selection'])}")
for s in removed:
    for key in ("original_path", "captions_path"):
        if s.get(key):
            p = ROOT / s[key]
            if p.exists():
                p.unlink()
                print("deleted", s[key])
# processed output, if any
for p in (ROOT / "processed_720p" / "nasa_image_video_library").glob(
        "nasa_nil_vid_gsfc-20130926-artemis*"):
    p.unlink()
    print("deleted", p.name)
