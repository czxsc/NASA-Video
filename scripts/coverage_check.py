"""Cross-check candidates_all.jsonl against plan section 3.1 topic lines.
Prints per-line and per-term counts so gaps are visible."""
import json
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent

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
