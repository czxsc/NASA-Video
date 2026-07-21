"""Where did the gap-topic videos go? Search the full scored pool for gap terms
and show each match's bucket + visual verdict."""
import json
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
scored = [json.loads(l) for l in (ROOT / "cache" / "scored.jsonl").open(encoding="utf-8")]
enr = {json.loads(l)["nasa_id"]: json.loads(l).get("visual_verdict")
       for l in (ROOT / "cache" / "enriched.jsonl").open(encoding="utf-8")}

GAPS = {
    "phytoplankton": r"phytoplankton|ocean color|algal|chlorophyll|bloom",
    "night_lights": r"night ?lights?|nighttime lights?|earth at night|city lights|black marble",
    "smoke": r"\bsmoke\b",
    "land_cover": r"land cover|land use change|urbaniz",
}
for name, pat in GAPS.items():
    print(f"=== {name} ===")
    for r in scored:
        text = f"{r['title']} {' '.join(r.get('keywords') or [])} {r.get('description','')}"
        if re.search(pat, text, re.I):
            v = enr.get(r["nasa_id"]) or "-"
            b = r["signals"]["text_bucket"]
            print(f"  [{b:15s}/{v:7s}] {r['title'][:85]!r}")
    print()
