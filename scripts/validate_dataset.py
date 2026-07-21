"""Validate this deliverable end to end: candidate-pool sanity, topic coverage
against plan section 3.1, and final-deliverable schema/file checks.

Consolidates three former standalone QA scripts (candidate-pool sanity check,
section-3.1 coverage check, deliverable spot-check) into one entrypoint to
run before turning in the package.
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent


def check_candidate_pool() -> None:
    print("=" * 30, "1. Candidate pool sanity", "=" * 30)
    cands = [json.loads(l) for l in (ROOT / "metadata" / "candidates_all.jsonl").open(encoding="utf-8")]
    enr = [json.loads(l) for l in (ROOT / "cache" / "enriched.jsonl").open(encoding="utf-8")]

    print("enriched total:", len(enr), "verdicts:", Counter(r["visual_verdict"] for r in enr))
    print("candidates:", len(cands))
    print("manual_review_required:", sum(1 for c in cands if c["manual_review_required"]))
    print("visual verdict in candidates:", Counter(c["score_breakdown"]["visual_verdict"] for c in cands))

    no_cap = [c for c in cands if c["caption_status"] != "official_caption"]
    print("without official caption:", len(no_cap))
    print("missing asset url:", sum(1 for c in cands if not c["asset_original_url"]))
    ids = Counter(c["media_id"] for c in cands)
    print("dup media_ids:", [k for k, v in ids.items() if v > 1])
    okrev = {r["nasa_id"] for r in enr if r["visual_verdict"] != "reject"}
    have = {c["official_id"] for c in cands}
    print("in shortlist but not candidates:", okrev - have)
    print()


# section 3.1 lines, term -> regex
SECTION_31 = {
    "1 earth from space / satellite / orbital view": {
        "earth from space": r"earth from space|earth views?|from orbit",
        "satellite view": r"satellite",
        "orbital/ISS view": r"\biss\b|space station|orbital",
    },
    "2 earth observation / science visualization": {
        "earth observation": r"earth observ",
        "visualization": r"visualization|data viz",
    },
    "3 land surface / vegetation / forest / desert / mountain / river / lake": {
        "land surface": r"land surface|land cover|landsat",
        "vegetation": r"vegetation|crop|agricultur",
        "forest": r"forest|deforest",
        "desert": r"desert|dune",
        "mountain": r"mountain|glacier valley|himalaya|andes",
        "river": r"\briver\b|delta",
        "lake": r"\blake\b|reservoir",
    },
    "4 ocean / current / SST / sea ice / phytoplankton": {
        "ocean": r"\bocean\b|marine",
        "ocean current": r"current|gulf stream",
        "sea surface temperature": r"sea surface temp|\bsst\b",
        "sea ice": r"sea ice|iceberg|ice shelf|ice sheet",
        "phytoplankton": r"phytoplankton|ocean color|algal|bloom",
    },
    "5 disasters: wildfire/smoke/flood/drought/hurricane/typhoon/volcano/ash/dust/severe/snowstorm": {
        "wildfire": r"wildfire|\bfires?\b|burn",
        "smoke": r"smoke",
        "flood": r"flood",
        "drought": r"drought",
        "hurricane": r"hurricane",
        "typhoon/cyclone": r"typhoon|cyclone|tropical storm",
        "volcano/ash": r"volcan|eruption|\bash\b|lava",
        "dust storm": r"\bdust\b|sandstorm|haboob",
        "severe weather": r"severe weather|tornado|lightning|hail|derecho",
        "snowstorm": r"snowstorm|blizzard|winter storm|nor'?easter|snowfall",
    },
    "6 climate / cloud / precipitation / aerosol / carbon / air quality / hazard": {
        "climate": r"climate|warming|el ni",
        "cloud": r"\bclouds?\b",
        "precipitation": r"precipitation|rainfall|\brain\b|monsoon|\bgpm\b|trmm",
        "aerosol": r"aerosol",
        "carbon": r"carbon|co2|methane",
        "air quality": r"air quality|pollution|ozone",
    },
    "7 night lights / city lights / urban expansion / land cover change": {
        "night lights": r"night ?lights?|nighttime lights?|earth at night|city lights|holiday lights|black marble|lights from space",
        "urban expansion": r"urban|las vegas|phoenix",
        "land cover change": r"land cover|land use|timelapse, 19|landsat.*(?:19|20)\d\d",
    },
}


def check_topic_coverage() -> None:
    print("=" * 30, "2. Topic coverage vs plan section 3.1", "=" * 30)
    cands = [json.loads(l) for l in (ROOT / "metadata" / "candidates_all.jsonl").open(encoding="utf-8")]
    print(f"{len(cands)} candidates\n")
    uncovered = []
    for line, terms in SECTION_31.items():
        print(f"=== {line} ===")
        for term, pat in terms.items():
            hits = [c for c in cands
                    if re.search(pat, f"{c['video_title']} {' '.join(c['topics'])} "
                                      f"{' '.join(c.get('score_breakdown', {}).keys())} "
                                      f"{(c['official_description'] or '')}", re.I)]
            dl = sum(1 for c in hits if c["decision"] == "download")
            flag = "  <-- GAP" if dl < 3 else ""
            print(f"  {term:28s} total={len(hits):3d} download={dl:3d}{flag}")
            if dl < 3:
                uncovered.append(term)
        print()
    print("gap terms:", uncovered)
    print()


def check_final_deliverables() -> None:
    print("=" * 30, "3. Final deliverable spot-check", "=" * 30)
    import csv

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


def main() -> None:
    check_candidate_pool()
    check_topic_coverage()
    check_final_deliverables()


if __name__ == "__main__":
    main()
