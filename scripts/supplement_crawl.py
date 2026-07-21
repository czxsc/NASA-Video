"""Supplemental crawl targeting plan section 3.1 gap topics (phytoplankton /
ocean color, night lights, smoke, plus weak terms). Appends only new unique
nasa_ids to cache/search_raw.jsonl and lists them in cache/new_ids.json."""

import json
import sys
import time
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
from crawl_nasa_library import CACHE, PAGE_SIZE, clean_text, fetch  # noqa: E402

GAP_QUERIES = [
    "phytoplankton bloom", "algal bloom", "chlorophyll", "ocean biology",
    "seawifs", "ocean color earth",
    "black marble", "nighttime imagery", "suomi npp night", "day night band",
    "smoke plume", "smoke transport", "aerosols smoke", "fires from space",
    "ozone hole", "sea level rise", "greenland melt", "ice melt satellite",
    "lightning mapper", "lake effect snow", "noreaster",
    "blue marble", "epic dscovr", "world of change", "earth time lapse",
    "landsat timelapse", "deforestation satellite", "urbanization",
]
MAX_PAGES = 10


def main() -> None:
    raw_path = CACHE / "search_raw.jsonl"
    seen = {json.loads(l)["nasa_id"] for l in raw_path.open(encoding="utf-8")}
    session = requests.Session()
    session.headers["User-Agent"] = "earth-overhead-dataset-research-crawler"

    new_ids = []
    with raw_path.open("a", encoding="utf-8") as out:
        for q in GAP_QUERIES:
            added = 0
            for page in range(1, MAX_PAGES + 1):
                data = fetch(session, {"q": q, "media_type": "video",
                                       "page": page, "page_size": PAGE_SIZE})
                if not data:
                    break
                items = data.get("collection", {}).get("items", [])
                if not items:
                    break
                for item in items:
                    d = (item.get("data") or [{}])[0]
                    nasa_id = d.get("nasa_id")
                    if not nasa_id or nasa_id in seen:
                        continue
                    seen.add(nasa_id)
                    preview = None
                    for link in item.get("links") or []:
                        if link.get("rel") == "preview":
                            preview = link.get("href")
                            break
                    out.write(json.dumps({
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
                        "matched_queries": [f"gap:{q}"],
                    }, ensure_ascii=False) + "\n")
                    new_ids.append(nasa_id)
                    added += 1
                total = data.get("collection", {}).get("metadata", {}).get("total_hits")
                time.sleep(0.4)
                if page * PAGE_SIZE >= (total or 0):
                    break
            print(f"[gap] {q!r}: +{added}", flush=True)

    (CACHE / "new_ids.json").write_text(json.dumps(new_ids, indent=1), encoding="utf-8")
    print(f"total new: {len(new_ids)}")


if __name__ == "__main__":
    main()
