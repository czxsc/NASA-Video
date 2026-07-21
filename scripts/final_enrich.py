"""Consolidate all screening rounds into one verdict map, enrich any admitted
item that lacks asset info, and rewrite cache/enriched.jsonl.

Verdict precedence:
  round 1 visual_verdicts  ->  reconsider.json overrides (direct_admit,
  frame_admit -> ok; frame_admit_review -> review; frame_reject -> reject)
  plus round 2 new_verdicts for items screened via newsheets.
"""

import json
import sys
import time
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
from enrich_assets import get_json, parse_duration, parse_resolution  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "cache"
ASSET_URL = "https://images-api.nasa.gov/asset/{}"
META_URL = "https://images-api.nasa.gov/metadata/{}"


def build_verdict_map() -> dict[str, str]:
    sheet_map = json.loads((CACHE / "sheets" / "sheet_map.json").read_text(encoding="utf-8"))
    v1 = json.loads((CACHE / "visual_verdicts.json").read_text(encoding="utf-8"))
    rec = json.loads((CACHE / "reconsider.json").read_text(encoding="utf-8"))
    verdict: dict[str, str] = {}
    for kind in ("ok", "review", "reject"):
        for i in v1[kind]:
            verdict[sheet_map[str(i)]["nasa_id"]] = kind
    for i in rec["direct_admit"] + rec["frame_admit"]:
        verdict[sheet_map[str(i)]["nasa_id"]] = "ok"
    for i in rec["frame_admit_review"]:
        verdict[sheet_map[str(i)]["nasa_id"]] = "review"
    for i in rec["frame_reject"]:
        verdict[sheet_map[str(i)]["nasa_id"]] = "reject"

    nmap = json.loads((CACHE / "newsheets" / "nsheet_map.json").read_text(encoding="utf-8"))
    v2 = json.loads((CACHE / "new_verdicts.json").read_text(encoding="utf-8"))
    for kind in ("ok", "review", "reject"):
        for i in v2[kind]:
            verdict[nmap[str(i)]["nasa_id"]] = kind
    return verdict


def main() -> None:
    verdict = build_verdict_map()
    scored = {json.loads(l)["nasa_id"]: json.loads(l)
              for l in (CACHE / "scored.jsonl").open(encoding="utf-8")}
    old_assets = {}
    enr_path = CACHE / "enriched.jsonl"
    if enr_path.exists():
        for l in enr_path.open(encoding="utf-8"):
            r = json.loads(l)
            if r.get("asset"):
                old_assets[r["nasa_id"]] = r["asset"]

    session = requests.Session()
    session.headers["User-Agent"] = "earth-overhead-dataset-research-crawler"

    out_recs = []
    fetched = 0
    for nasa_id, v in verdict.items():
        rec = scored[nasa_id]
        rec["visual_verdict"] = v
        if v in ("ok", "review"):
            asset = old_assets.get(nasa_id)
            if not asset:
                manifest = get_json(session, ASSET_URL.format(nasa_id))
                files = []
                if manifest:
                    files = [it.get("href", "") for it in
                             manifest.get("collection", {}).get("items", [])]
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
                duration = resolution = None
                meta_loc = get_json(session, META_URL.format(nasa_id))
                if meta_loc and meta_loc.get("location"):
                    meta = get_json(session, meta_loc["location"])
                    if isinstance(meta, dict):
                        duration = parse_duration(meta)
                        resolution = parse_resolution(meta)
                asset = {
                    "all_mp4": mp4s, "other_video": movs,
                    "captions_files": captions, "best_video_url": best,
                    "has_caption": bool(captions), "has_video_asset": bool(best),
                    "duration_sec": duration, "resolution_original": resolution,
                }
                fetched += 1
                time.sleep(0.25)
            rec["asset"] = asset
        out_recs.append(rec)

    with enr_path.open("w", encoding="utf-8") as f:
        for r in out_recs:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    n_ok = sum(1 for r in out_recs if r["visual_verdict"] == "ok")
    n_rev = sum(1 for r in out_recs if r["visual_verdict"] == "review")
    n_rej = sum(1 for r in out_recs if r["visual_verdict"] == "reject")
    print(f"enriched.jsonl rewritten: {len(out_recs)} records "
          f"(ok={n_ok}, review={n_rev}, reject={n_rej}); {fetched} newly fetched")


if __name__ == "__main__":
    main()
