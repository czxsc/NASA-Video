"""Stage 5: Emit metadata/candidates_all.jsonl in the plan section 8.1 schema.

Input: cache/enriched.jsonl (screened candidates with visual verdicts and,
for ok/review items, asset manifests + duration metadata).

Final download_score recomputed with all formula terms (plan section 12):
  3*overhead + 3*caption + 2*earth_sci + 2*disaster + 1*asset + 1*long_desc
  - 3*talking_head - 4*non_earth - 5*rights
Visual verdicts override text guesses for overhead/talking-head: a tile
confirmed as overhead satellite/viz footage gets overhead=1, talking_head=0;
visual rejects are excluded from the candidate pool (kept in
cache/visual_rejected.jsonl for the audit trail).

Decision (plan section 12): score>=7 download, 4-6 manual_review, <4 reject.
Any third-party-rights evidence or unresolved visual verdict forces
manual_review_required=true.
"""

import hashlib
import json
import re
import unicodedata
from collections import Counter
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "cache"
META = ROOT / "metadata"
META.mkdir(exist_ok=True)

TODAY = date.today().isoformat()
SOURCE = "NASA Image and Video Library"
SOURCE_CODE = "nasa_nil"

TOPIC_MAP = {
    "hurricane": ["hurricane", "typhoon", "cyclone", "tropical storm"],
    "wildfire": ["wildfire", "fire", "smoke", "burn"],
    "flood": ["flood"],
    "volcano": ["volcano", "volcanic", "eruption", "ash"],
    "dust": ["dust", "sandstorm", "haboob"],
    "severe_weather": ["severe weather", "tornado", "lightning", "blizzard", "snowstorm", "winter storm", "storm"],
    "precipitation": ["precipitation", "rain", "gpm", "trmm", "monsoon", "snowfall"],
    "ocean": ["ocean", "sea surface", "sst", "phytoplankton", "salinity", "sea level", "current", "gulf stream"],
    "ice_snow": ["sea ice", "glacier", "ice sheet", "iceberg", "snow", "arctic", "antarctic", "greenland", "melt"],
    "climate": ["climate", "temperature", "warming", "carbon", "co2", "methane", "el nino", "el niño"],
    "aerosol_air_quality": ["aerosol", "air quality", "pollution", "ozone"],
    "clouds": ["cloud"],
    "land_vegetation": ["vegetation", "land cover", "landsat", "agriculture", "crop", "forest", "deforestation", "drought"],
    "night_lights": ["night lights", "nighttime lights", "city lights", "earth at night"],
    "urban": ["urban", "city growth"],
    "satellite": ["satellite", "goes", "landsat", "modis", "viirs", "suomi"],
    "iss_earth_view": ["iss", "space station", "expedition"],
    "earth_visualization": ["visualization", "earth science"],
}


def slugify(title: str, max_len: int = 60) -> str:
    title = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode("ascii")
    title = title.lower()
    title = re.sub(r"[^a-z0-9]+", "-", title)
    title = re.sub(r"-+", "-", title).strip("-")
    return title[:max_len].strip("-") or "untitled"


def topics_for(text: str) -> list[str]:
    text = text.lower()
    out = [t for t, terms in TOPIC_MAP.items() if any(w in text for w in terms)]
    return out or ["earth_science"]


def view_type_for(rec: dict, text: str) -> str:
    text = text.lower()
    if re.search(r"\biss\b|space station|expedition", text):
        return "iss_earth_view"
    if any(w in text for w in ("visualization", "model", "simulation", "data viz")):
        return "scientific_visualization"
    return "satellite_overhead"


def main() -> None:
    recs = [json.loads(l) for l in (CACHE / "enriched.jsonl").open(encoding="utf-8")]

    candidates, visual_rejects = [], []
    decisions = Counter()
    dur_total = 0.0
    dur_known = 0

    for rec in recs:
        if rec["visual_verdict"] == "reject":
            visual_rejects.append(rec)
            continue

        s = rec["signals"]
        asset = rec.get("asset", {})
        confirmed = rec["visual_verdict"] == "ok"

        overhead = 1 if confirmed else s["overhead_or_satellite_view"]
        talking_head = 0 if confirmed else s["talking_head_dominant"]
        has_caption = 1 if asset.get("has_caption") else 0

        res = asset.get("resolution_original")
        if res:
            try:
                w = int(res.lower().split("x")[0])
                has_hd = 1 if w >= 1280 else 0
            except ValueError:
                has_hd = 1 if asset.get("has_video_asset") else 0
        else:
            has_hd = 1 if asset.get("has_video_asset") else 0  # verify at download

        score = (
            3 * overhead + 3 * has_caption
            + 2 * s["earth_science_relevance"] + 2 * s["natural_process_or_disaster"]
            + 1 * has_hd + 1 * s["long_description_available"]
            - 3 * talking_head - 4 * s["non_earth_topic"]
            - 5 * s["third_party_rights_warning"]
        )

        manual_review = (
            rec["visual_verdict"] == "review"
            or bool(s["third_party_rights_warning"])
        )
        if not asset.get("has_video_asset"):
            decision = "reject_no_asset"
        elif manual_review or 4 <= score < 7:
            decision = "manual_review"
            manual_review = True
        elif score >= 7:
            decision = "download"
        else:
            decision = "reject"
        decisions[decision] += 1

        nasa_id = rec["nasa_id"]
        short_hash = hashlib.sha1(
            (f"https://images.nasa.gov/details/{nasa_id}" + (asset.get("best_video_url") or "")).encode()
        ).hexdigest()[:8]
        media_id = f"NASA_NIL_VID_{nasa_id[:40]}_{short_hash}"
        slug = slugify(rec["title"])
        base = f"{SOURCE_CODE}_vid_{slugify(nasa_id, 50)}_{slug}"

        rights_bits = []
        if s["third_party_rights_warning"]:
            rights_bits.append(f"possible third-party content: {s['rights_evidence']}")
        rights_notice = (
            "Official NASA media per NASA Media Usage Guidelines; " +
            ("; ".join(rights_bits) if rights_bits else "no page-specific restriction found.")
        )

        dur = asset.get("duration_sec")
        if dur:
            dur_total += dur
            dur_known += 1

        full_text = f"{rec['title']} {' '.join(rec.get('keywords') or [])} {rec.get('description','')}"
        captions_files = asset.get("captions_files") or []

        candidates.append({
            "media_id": media_id,
            "media_type": "video",
            "video_id": media_id,
            "video_title": rec["title"],
            "source": SOURCE,
            "source_code": SOURCE_CODE,
            "source_url": f"https://images.nasa.gov/details/{nasa_id}",
            "official_id": nasa_id,
            "publication_date": (rec.get("date_created") or "")[:10] or None,
            "official_description": rec.get("description") or None,
            "official_transcript": None,
            "official_caption_text": None,
            "reconstructed_narration": None,
            "narration_source": None,
            "narration_confidence": None,
            "topics": topics_for(full_text),
            "view_type": view_type_for(rec, full_text),
            "asset_original_url": asset.get("best_video_url"),
            "asset_all_video_urls": (asset.get("all_mp4") or []) + (asset.get("other_video") or []),
            "asset_downloaded_path": None,
            "processed_720p_path": None,
            "planned_original_path": f"raw/videos/nasa_image_video_library/{base}_original.mp4",
            "planned_720p_path": f"processed_720p/nasa_image_video_library/{base}_720p.mp4",
            "transcript_url": captions_files[0] if captions_files else None,
            "transcript_path": None,
            "caption_status": "official_caption" if has_caption else (
                "official_description" if (rec.get("description") or "").strip() else "missing_text"),
            "duration_sec": dur,
            "resolution_original": asset.get("resolution_original"),
            "resolution_processed": None,
            "fps": None,
            "audio_present": None,
            "center": rec.get("center"),
            "credit": f"NASA{('/' + rec['center']) if rec.get('center') else ''}",
            "rights_notice": rights_notice,
            "manual_review_required": manual_review,
            "download_score": score,
            "score_breakdown": {
                "overhead_or_satellite_view": overhead,
                "has_transcript_or_caption": has_caption,
                "earth_science_relevance": s["earth_science_relevance"],
                "natural_process_or_disaster": s["natural_process_or_disaster"],
                "has_720p_or_1080p_asset": has_hd,
                "long_description_available": s["long_description_available"],
                "talking_head_dominant": talking_head,
                "non_earth_topic": s["non_earth_topic"],
                "third_party_rights_warning": s["third_party_rights_warning"],
                "visual_verdict": rec["visual_verdict"],
                "text_bucket": s["text_bucket"],
            },
            "decision": decision,
            "download_date": None,
            "crawl_date": TODAY,
            "sha256_original": None,
            "sha256_720p": None,
        })

    candidates.sort(key=lambda c: -c["download_score"])
    with (META / "candidates_all.jsonl").open("w", encoding="utf-8") as f:
        for c in candidates:
            f.write(json.dumps(c, ensure_ascii=False) + "\n")
    with (CACHE / "visual_rejected.jsonl").open("w", encoding="utf-8") as f:
        for r in visual_rejects:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    print(f"candidates_all.jsonl: {len(candidates)} records")
    for d, c in decisions.most_common():
        print(f"  {d:16s} {c}")
    print(f"visual rejects (audit): {len(visual_rejects)}")
    caption_n = sum(1 for c in candidates if c['caption_status'] == 'official_caption')
    print(f"official captions: {caption_n}/{len(candidates)}")
    print(f"duration known for {dur_known}: total {dur_total/3600:.2f} h "
          f"(download-bucket estimate scales accordingly)")
    dl = [c for c in candidates if c["decision"] == "download"]
    dl_dur = sum(c["duration_sec"] or 0 for c in dl)
    dl_known = sum(1 for c in dl if c["duration_sec"])
    print(f"download bucket: {len(dl)} videos, known duration {dl_dur/3600:.2f} h over {dl_known} items")
    topic_counts = Counter(t for c in dl for t in c["topics"])
    print("download-bucket topics:", dict(topic_counts.most_common(12)))


if __name__ == "__main__":
    main()
