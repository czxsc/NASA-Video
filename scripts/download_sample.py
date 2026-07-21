"""Part 2 stage 1: select a topic-covering sample from the download bucket and
download videos + caption files.

Selection: for each topic category (priority order below), take up to
PER_TOPIC unused download-bucket candidates ranked by score then preferred
duration (1-10 min). A video counts for every topic it carries, so the sample
stays compact while covering the vast majority of categories.

Variant choice per plan 6.2: prefer ~large (usually 1080p) over ~orig (often
4K) to keep the sample light — the chosen URL is recorded as the downloaded
asset; anything over SIZE_CAP falls back to the next smaller variant.

Writes raw/videos/nasa_image_video_library/*_original.mp4,
       transcripts/nasa_image_video_library/*.vtt/.srt,
       cache/sample_selection.json, logs/download.log
"""

import json
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "raw" / "videos" / "nasa_image_video_library"
TRANS = ROOT / "transcripts" / "nasa_image_video_library"
LOGS = ROOT / "logs"
for p in (RAW, TRANS, LOGS, ROOT / "cache"):
    p.mkdir(parents=True, exist_ok=True)

TOPIC_PRIORITY = [
    "hurricane", "wildfire", "flood", "volcano", "dust", "severe_weather",
    "precipitation", "ocean", "ice_snow", "climate", "aerosol_air_quality",
    "clouds", "land_vegetation", "night_lights", "urban", "iss_earth_view",
    "earth_visualization", "satellite",
]
PER_TOPIC = 2
MAX_TOTAL = 40
SIZE_CAP = 1_500_000_000


def pick_url(c: dict) -> str | None:
    urls = c.get("asset_all_video_urls") or []
    mp4s = [u for u in urls if u.lower().endswith(".mp4")]
    for pat in ("~large", "~orig", "~medium"):
        for u in mp4s:
            if pat in u.lower():
                return u
    return mp4s[0] if mp4s else (c.get("asset_original_url"))


def dur_pref(c: dict) -> int:
    d = c.get("duration_sec")
    if d is None:
        return 1
    return 0 if 60 <= d <= 600 else (1 if 20 <= d <= 900 else 2)


def main() -> None:
    cands = [json.loads(l) for l in
             (ROOT / "metadata" / "candidates_all.jsonl").open(encoding="utf-8")]
    pool = [c for c in cands if c["decision"] == "download"]

    chosen: dict[str, dict] = {}
    coverage: dict[str, list[str]] = {}
    for topic in TOPIC_PRIORITY:
        topic_cands = sorted(
            (c for c in pool if topic in c["topics"]),
            key=lambda c: (dur_pref(c), -c["download_score"]))
        # each topic contributes up to PER_TOPIC videos NOT already chosen, so
        # multi-topic videos don't starve later categories of fresh picks
        added = 0
        for c in topic_cands:
            if added >= PER_TOPIC or len(chosen) >= MAX_TOTAL:
                break
            if c["media_id"] in chosen:
                continue
            chosen[c["media_id"]] = c
            added += 1
        coverage[topic] = [c["media_id"] for c in chosen.values() if topic in c["topics"]]

    session = requests.Session()
    session.headers["User-Agent"] = "earth-overhead-dataset-research-crawler"
    log = (LOGS / "download.log").open("a", encoding="utf-8")
    selection = []

    for c in chosen.values():
        base = Path(c["planned_original_path"]).stem.replace("_original", "")
        url = pick_url(c)
        if not url:
            log.write(f"SKIP no-url {c['media_id']}\n")
            continue
        # size guard with fallback to smaller variants
        urls_by_pref = [url] + [u for u in (c.get("asset_all_video_urls") or [])
                                if u != url and u.lower().endswith(".mp4")
                                and ("~medium" in u.lower() or "~small" in u.lower())]
        dest = RAW / f"{base}_original.mp4"
        got = None
        for u in urls_by_pref:
            try:
                h = session.head(u, timeout=30, allow_redirects=True)
                size = int(h.headers.get("Content-Length") or 0)
                if size > SIZE_CAP:
                    log.write(f"FALLBACK too-big {size} {u}\n")
                    continue
                if not dest.exists() or dest.stat().st_size != size or size == 0:
                    with session.get(u, stream=True, timeout=300) as r:
                        r.raise_for_status()
                        with dest.open("wb") as f:
                            for chunk in r.iter_content(1 << 20):
                                f.write(chunk)
                got = u
                break
            except (requests.RequestException, OSError) as e:
                log.write(f"ERROR {c['media_id']} {u}: {e}\n")
        if not got:
            log.write(f"FAIL all-variants {c['media_id']}\n")
            continue

        cap_path = None
        if c.get("transcript_url"):
            ext = c["transcript_url"].rsplit(".", 1)[-1].lower()
            cap_path = TRANS / f"{base}_captions.{ext}"
            try:
                r = session.get(c["transcript_url"], timeout=60)
                if r.status_code == 200:
                    cap_path.write_bytes(r.content)
                else:
                    cap_path = None
            except requests.RequestException:
                cap_path = None

        selection.append({
            "media_id": c["media_id"],
            "downloaded_url": got,
            "original_path": str(dest.relative_to(ROOT)).replace("\\", "/"),
            "captions_path": (str(cap_path.relative_to(ROOT)).replace("\\", "/")
                              if cap_path else None),
        })
        log.write(f"OK {c['media_id']} <- {got}\n")
        print(f"[dl] {c['media_id'][:60]} ok", flush=True)
        time.sleep(0.3)

    (ROOT / "cache" / "sample_selection.json").write_text(
        json.dumps({"selection": selection, "coverage": coverage},
                   ensure_ascii=False, indent=1), encoding="utf-8")
    log.close()
    print(f"downloaded {len(selection)}/{len(chosen)} selected videos")
    print("coverage:", {t: len(v) for t, v in coverage.items()})


if __name__ == "__main__":
    main()
