"""Stage 4: Asset enrichment for candidates that survived visual screening.

For every shortlisted item with visual verdict ok/review:
  - fetch the asset manifest (video file variants, captions files)
  - fetch the exiftool metadata JSON to extract duration / resolution
Fills the two score components the text stage could not know
(has_transcript_or_caption, has_720p_or_1080p_asset).

Reads  cache/scored.jsonl, cache/sheets/sheet_map.json, cache/visual_verdicts.json
Writes cache/enriched.jsonl
"""

import json
import re
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "cache"
ASSET_URL = "https://images-api.nasa.gov/asset/{}"
META_URL = "https://images-api.nasa.gov/metadata/{}"


def get_json(session, url, retries=3):
    for attempt in range(retries):
        try:
            r = session.get(url, timeout=30)
            if r.status_code == 200:
                return r.json()
            if r.status_code == 404:
                return None
            time.sleep(2 ** attempt)
        except requests.RequestException:
            time.sleep(2 ** attempt)
    return None


def parse_duration(meta: dict) -> float | None:
    for k, v in meta.items():
        if "duration" not in k.lower():
            continue
        if isinstance(v, (int, float)):
            return float(v)
        if isinstance(v, str):
            m = re.match(r"^(\d+):(\d+):(\d+(?:\.\d+)?)$", v.strip())
            if m:
                return int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3])
            m = re.match(r"^(\d+(?:\.\d+)?)\s*s?$", v.strip())
            if m:
                return float(m[1])
    return None


def parse_resolution(meta: dict) -> str | None:
    w = meta.get("EXIF:ImageWidth") or meta.get("QuickTime:ImageWidth") or meta.get("File:ImageWidth")
    h = meta.get("EXIF:ImageHeight") or meta.get("QuickTime:ImageHeight") or meta.get("File:ImageHeight")
    if w and h:
        return f"{w}x{h}"
    for k, v in meta.items():
        if k.lower().endswith("imagesize") and isinstance(v, str):
            return v.replace(" ", "x")
    return None


def main() -> None:
    recs = {json.loads(l)["nasa_id"]: json.loads(l)
            for l in (CACHE / "scored.jsonl").open(encoding="utf-8")}
    sheet_map = json.loads((CACHE / "sheets" / "sheet_map.json").read_text(encoding="utf-8"))
    verdicts = json.loads((CACHE / "visual_verdicts.json").read_text(encoding="utf-8"))

    idx_verdict = {}
    for v in ("ok", "review", "reject"):
        for i in verdicts[v]:
            idx_verdict[str(i)] = v
    # sanity: every sheet tile must have exactly one verdict
    missing = [i for i in sheet_map if i not in idx_verdict]
    dupes = len(verdicts["ok"]) + len(verdicts["review"]) + len(verdicts["reject"]) - len(idx_verdict)
    if missing or dupes:
        raise SystemExit(f"verdict mismatch: missing={missing} dupes={dupes}")

    session = requests.Session()
    session.headers["User-Agent"] = "earth-overhead-dataset-research-crawler"

    out = (CACHE / "enriched.jsonl").open("w", encoding="utf-8")
    n = 0
    for idx, info in sheet_map.items():
        verdict = idx_verdict[idx]
        rec = recs[info["nasa_id"]]
        rec["visual_verdict"] = verdict
        rec["sheet_index"] = int(idx)
        if verdict == "reject":
            out.write(json.dumps(rec, ensure_ascii=False) + "\n")
            continue

        nasa_id = rec["nasa_id"]
        manifest = get_json(session, ASSET_URL.format(nasa_id))
        files = []
        if manifest:
            files = [it.get("href", "") for it in manifest.get("collection", {}).get("items", [])]
        mp4s = [f for f in files if f.lower().endswith(".mp4")]
        movs = [f for f in files if f.lower().endswith((".mov", ".webm", ".m4v"))]
        captions = [f for f in files if f.lower().endswith((".srt", ".vtt"))]

        def pick(patterns):
            for p in patterns:
                for f in mp4s:
                    if p in f.lower():
                        return f
            return None

        best = pick(["~orig", "orig"]) or pick(["~large", "large"]) or \
            (mp4s[0] if mp4s else None) or (movs[0] if movs else None)

        duration = None
        resolution = None
        meta_loc = get_json(session, META_URL.format(nasa_id))
        if meta_loc and meta_loc.get("location"):
            meta = get_json(session, meta_loc["location"])
            if isinstance(meta, dict):
                duration = parse_duration(meta)
                resolution = parse_resolution(meta)

        rec["asset"] = {
            "all_mp4": mp4s,
            "other_video": movs,
            "captions_files": captions,
            "best_video_url": best,
            "has_caption": bool(captions),
            "has_video_asset": bool(best),
            "duration_sec": duration,
            "resolution_original": resolution,
        }
        out.write(json.dumps(rec, ensure_ascii=False) + "\n")
        n += 1
        if n % 25 == 0:
            print(f"enriched {n}", flush=True)
        time.sleep(0.25)

    out.close()
    print(f"done: {n} enriched (plus visual rejects passed through)")


if __name__ == "__main__":
    main()
