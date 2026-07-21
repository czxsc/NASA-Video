"""Stage 1: Crawl NASA Image and Video Library search API for Earth-related video candidates.

Queries images-api.nasa.gov/search with media_type=video across Earth-science
keyword queries (plan section 11.2 plus overhead-view-targeted extras), paginates,
dedupes by nasa_id, and writes one raw record per unique video to
cache/search_raw.jsonl. No videos are downloaded at this stage.
"""

import html
import json
import re
import sys
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "cache"
LOGS = ROOT / "logs"
CACHE.mkdir(exist_ok=True)
LOGS.mkdir(exist_ok=True)

SEARCH_URL = "https://images-api.nasa.gov/search"
PAGE_SIZE = 100
MAX_PAGES = 20  # per query; API caps total results at 10k anyway
DELAY_SEC = 0.4

# Plan section 11.2 queries plus extras targeted at overhead/satellite footage,
# which is the visual style this dataset wants most.
QUERIES = [
    # plan 11.2
    "earth from space",
    "earth science",
    "earth observation",
    "satellite earth",
    "ISS earth",
    "climate",
    "ocean",
    "hurricane",
    "wildfire",
    "fire smoke",
    "flood",
    "volcano",
    "sea ice",
    "glacier",
    "clouds",
    "precipitation",
    "aerosol",
    "night lights",
    "land cover",
    # overhead-view targeted extras
    "satellite imagery",
    "goes satellite",
    "landsat",
    "modis",
    "suomi npp",
    "viirs",
    "sea surface temperature",
    "phytoplankton",
    "ocean color",
    "dust storm",
    "typhoon",
    "cyclone satellite",
    "snow cover",
    "ice sheet",
    "greenland ice",
    "antarctica ice",
    "drought",
    "air quality",
    "carbon dioxide",
    "vegetation",
    "deforestation",
    "urban growth",
    "city lights",
    "earth at night",
    "atmospheric river",
    "time lapse earth",
    "earth visualization",
    "nighttime earth",
]


def fetch(session: requests.Session, params: dict, retries: int = 3) -> dict | None:
    for attempt in range(retries):
        try:
            r = session.get(SEARCH_URL, params=params, timeout=30)
            if r.status_code == 200:
                return r.json()
            if r.status_code in (429, 500, 502, 503, 504):
                time.sleep(2 ** (attempt + 1))
                continue
            return None
        except requests.RequestException:
            time.sleep(2 ** (attempt + 1))
    return None


def clean_text(s: str | None) -> str:
    if not s:
        return ""
    s = html.unescape(s)
    s = re.sub(r"<[^>]+>", " ", s)
    s = re.sub(r"\s+", " ", s)
    return s.strip()


def main() -> None:
    session = requests.Session()
    session.headers["User-Agent"] = "earth-overhead-dataset-research-crawler"

    seen: dict[str, dict] = {}
    log_lines: list[str] = []

    for q in QUERIES:
        query_hits = 0
        for page in range(1, MAX_PAGES + 1):
            data = fetch(session, {
                "q": q,
                "media_type": "video",
                "page": page,
                "page_size": PAGE_SIZE,
            })
            if data is None:
                log_lines.append(f"ERROR query={q!r} page={page}: fetch failed")
                break
            items = data.get("collection", {}).get("items", [])
            if not items:
                break
            for item in items:
                d = (item.get("data") or [{}])[0]
                nasa_id = d.get("nasa_id")
                if not nasa_id:
                    continue
                if nasa_id in seen:
                    seen[nasa_id]["matched_queries"].append(q)
                    continue
                preview = None
                for link in item.get("links") or []:
                    if link.get("rel") == "preview":
                        preview = link.get("href")
                        break
                seen[nasa_id] = {
                    "nasa_id": nasa_id,
                    "title": clean_text(d.get("title")),
                    "description": clean_text(d.get("description")),
                    "description_508": clean_text(d.get("description_508")),
                    "keywords": d.get("keywords") or [],
                    "date_created": d.get("date_created"),
                    "center": d.get("center"),
                    "location": d.get("location"),
                    "secondary_creator": d.get("secondary_creator"),
                    "preview_url": preview,
                    "collection_href": item.get("href"),
                    "matched_queries": [q],
                }
                query_hits += 1
            total = data.get("collection", {}).get("metadata", {}).get("total_hits")
            time.sleep(DELAY_SEC)
            if page * PAGE_SIZE >= (total or 0):
                break
        log_lines.append(f"query={q!r}: {query_hits} new unique videos")
        print(f"[crawl] {q!r}: +{query_hits} new (pool={len(seen)})", flush=True)

    out = CACHE / "search_raw.jsonl"
    with out.open("w", encoding="utf-8") as f:
        for rec in seen.values():
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    (LOGS / "crawl.log").write_text(
        "\n".join(log_lines) + f"\nTOTAL unique videos: {len(seen)}\n", encoding="utf-8"
    )
    print(f"[crawl] wrote {len(seen)} unique video records -> {out}")


if __name__ == "__main__":
    sys.exit(main())
