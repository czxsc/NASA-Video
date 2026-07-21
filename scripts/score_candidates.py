"""Stage 2: Text-based scoring of crawled NASA library video candidates.

Implements the video_score formula from earth_overhead_video_download_plan.md
section 12. Two score components (has_transcript_or_caption,
has_720p_or_1080p_asset) require per-item asset lookups and are filled in by
enrich_assets.py for the shortlist; this stage computes the text-derivable
components and buckets candidates:

    text bucket "pass"    -> goes to asset enrichment + thumbnail screening
    text bucket "review"  -> manual review pool
    text bucket "reject"  -> rejected with reason

Reads  cache/search_raw.jsonl
Writes cache/scored.jsonl (all records, with score breakdown + bucket)
"""

import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "cache"

# --- signal vocabularies -----------------------------------------------------

SATELLITE_MISSIONS = [
    "goes", "landsat", "modis", "viirs", "suomi", "terra satellite", "aqua satellite",
    "aura", "icesat", "grace", "smap", "gpm", "trmm", "calipso", "cloudsat",
    "seawifs", "oco-2", "oco-3", "jason-", "topex", "sentinel-6", "himawari",
    "meteosat", "npp", "noaa-2", "aqua", "seastar", "quikscat", "aquarius",
    "pace satellite", "swot", "ecostress", "gedi", "tempo",
]

OVERHEAD_PATTERNS = [
    r"\bfrom space\b", r"\bfrom orbit\b", r"\bseen from\b", r"\bas seen by\b",
    r"\bsatellite (?:imagery|image|images|view|views|data|animation|loop|observations?)\b",
    r"\bearth observ", r"\bnighttime lights?\b", r"\bcity lights\b", r"\bearth at night\b",
    r"\bglobal (?:view|map|mosaic|imagery|animation)\b", r"\btime.?lapse\b",
    r"\bvisualization\b", r"\bdata visualization\b", r"\baerial\b", r"\boverhead\b",
    r"\bfull disk\b", r"\bgeostationary\b", r"\bpolar.?orbiting\b",
    r"\bspace station.{0,40}(?:earth|flyover|fly-over|pass)\b",
    r"\bearth.{0,40}space station\b",
    r"\biss views?\b", r"\bviews? of (?:hurricane|typhoon|cyclone|earth|the earth)\b",
    r"\bfly.?over\b", r"\bearth views?\b",
    r"\bblue marble\b", r"\bmonthly composites?\b", r"\bglobal composites?\b", r"\bglobe\b",
]

EARTH_SCIENCE_TERMS = [
    "earth science", "climate", "ocean", "sea surface", "sea level", "sea ice",
    "glacier", "ice sheet", "greenland", "antarctic", "arctic", "atmosphere",
    "aerosol", "carbon", "co2", "methane", "precipitation", "rainfall", "monsoon",
    "weather", "storm", "cloud", "vegetation", "land cover", "land surface",
    "deforestation", "phytoplankton", "ocean color", "coral", "salinity",
    "temperature", "drought", "snowpack", "snow cover", "air quality", "ozone",
    "algal bloom", "chlorophyll", "water quality", "harmful algal",
    "el nino", "el niño", "la nina", "la niña", "gulf stream", "current",
    "water cycle", "soil moisture", "groundwater", "wetland", "river", "lake",
    "urban", "nighttime lights", "earth observ",
]

DISASTER_TERMS = [
    "hurricane", "typhoon", "cyclone", "tropical storm", "wildfire", "fire",
    "smoke", "burn scar", "flood", "flooding", "volcano", "volcanic", "eruption",
    "ash plume", "lava", "dust storm", "sandstorm", "haboob", "tornado",
    "severe weather", "blizzard", "snowstorm", "winter storm", "ice storm",
    "landslide", "mudslide", "drought", "heat wave", "heatwave", "storm surge",
    "atmospheric river", "derecho", "lightning", "hail",
]

# Talking-head / documentary formats. Title hit = instant; description needs
# clear format words. These caused the bad candidates in the previous run.
TALKING_HEAD_TITLE = [
    "interview", "press conference", "news conference", "press briefing",
    "briefing", "media availability", "town hall", "panel", "discussion",
    "q&a", "question and answer", "speech", "remarks", "testimony", "hearing",
    "ceremony", "celebration", "anniversary event", "award", "welcome",
    "meet the", "profile", "behind the scenes", "this week @nasa",
    "this week at nasa", "sciencecast", "science cast", "nasa explorers",
    "webinar", "seminar", "lecture", "symposium", "workshop", "teleconference",
    "town-hall", "fireside", "keynote", "announcement", "statement",
    "talks with", "speaks with", "conversation with", "chat with",
    "what's up", "video file", "b-roll", "resource reel", "highlights",
    "vodcast", "podcast", "episode",
    "discuss", "experts", "asks nasa", "story time", "space to ground",
    "down to earth", "in-flight event", "crew news", "nomination video",
    "social", "stem", "students", "classroom",
    "faces of", "how to", "getting started", "tutorial", "teaser", "trailer",
    "olympics", "olympex dc", "media reel", "broll",
]

TALKING_HEAD_DESC = [
    "sits down with", "in this interview", "press conference", "news briefing",
    "answers questions", "media briefing", "spoke with reporters", "panel of",
    "hosted a discussion", "narrated tour of the studio", "in this episode",
    "talk show", "welcome remarks", "keynote address",
]

# Non-Earth topics. Title/keyword hit = strong; description patterns are
# scoped to avoid false hits like "since its launch, GOES-16...".
NON_EARTH_TITLE = [
    "mars", "moon", "lunar", "artemis", "apollo", "asteroid", "comet",
    "jupiter", "saturn", "pluto", "venus", "neptune", "uranus", "europa",
    "titan", "bennu", "psyche", "osiris", "galaxy", "nebula", "exoplanet",
    "black hole", "supernova", "hubble", "webb", "telescope", "deep space",
    "solar system", "heliophysics", "solar flare", "sun ", "sunspot",
    "solar eclipse", "parker solar", "solar dynamics", "launch", "liftoff",
    "countdown", "rocket", "sls", "orion", "crew dragon", "starliner",
    "soyuz", "spacewalk", "docking", "undocking", "landing", "splashdown",
    "space shuttle", "expedition crew", "astronaut", "cosmonaut", "crew-",
    "commercial crew", "cargo mission", "resupply", "engine test", "wind tunnel",
    "spacecraft assembly", "clean room", "mission control", "training",
    "space shuttle", "shuttle", "orbiter", "sts-", "vandenberg", "delta ii",
    "delta 2", "atlas v", "falcon 9", "payload", "fairing", "cygnus",
    "return to flight", "vehicle assembly",
]

NON_EARTH_DESC_PATTERNS = [
    r"\bon the (?:surface of the )?moon\b", r"\bmartian surface\b", r"\bon mars\b",
    r"\blunar surface\b", r"\bmission to (?:mars|the moon)\b",
    r"\blaunch(?:ed|es)? (?:of|from|atop|aboard)\b", r"\blaunch pad\b",
    r"\brocket\b", r"\bspacewalk\b", r"\bextravehicular activity\b",
    r"\bdock(?:s|ed|ing) (?:to|with)\b", r"\bdeep space\b", r"\bgalax(?:y|ies)\b",
    r"\bexoplanet\b", r"\bsolar flare\b", r"\bcoronal mass ejection\b",
    r"\bspace shuttle\b", r"\blaunch (?:readiness|manager|director|team|window|countdown)\b",
    r"\bre.?entry\b", r"\bastronauts? (?:aboard|train|prepare)\b",
]

# Exceptions that rescue a non-Earth hit (aurora / earth-facing solar effects
# with environmental interpretation, per plan 9.3).
EARTH_RESCUE = [
    r"\baurora\b", r"\bearth'?s (?:atmosphere|magnetic field|climate)\b",
    # DSCOVR is an Earth-observing mission; its name must not trip "deep space"
    r"\bdeep space climate observatory\b", r"\bdscovr\b", r"\bepic\b",
]

RIGHTS_PATTERNS = [
    r"\bcopyright\b", r"all rights reserved", r"\bgetty\b", r"\bshutterstock\b",
    r"licensed (?:music|footage)", r"stock footage", r"\bbbc\b",
    r"national geographic", r"\bdiscovery channel\b", r"\bnetflix\b",
    r"courtesy of (?!nasa|noaa|the national|usgs|esa/nasa)",
]


def any_term(text: str, terms: list[str]) -> str | None:
    # text is normalized (see norm()); normalize terms the same way so
    # hyphenated vocab entries like "oco-2" still match.
    for t in terms:
        if re.sub(r"[_\-]+", " ", t) in text:
            return t
    return None


def any_pattern(text: str, patterns: list[str]) -> str | None:
    for p in patterns:
        if re.search(p, text):
            return p
    return None


def norm(s: str) -> str:
    # Filename-style titles use _ and - as separators; normalize so phrase
    # matching works on e.g. "Expedition_63_Crew_News_Conference".
    return re.sub(r"[_\-]+", " ", s.lower())


def score_record(rec: dict) -> dict:
    title = norm(rec.get("title") or "")
    desc = norm(rec.get("description") or "")
    kw = norm(" ".join(rec.get("keywords") or []))
    title_kw = f"{title} {kw}"
    full = f"{title} {kw} {desc}"

    signals: dict = {}

    overhead = 1 if (
        any_term(full, SATELLITE_MISSIONS)
        or any_pattern(full, OVERHEAD_PATTERNS)
    ) else 0
    signals["overhead_or_satellite_view"] = overhead

    earth_sci = 1 if any_term(full, EARTH_SCIENCE_TERMS) else 0
    signals["earth_science_relevance"] = earth_sci

    disaster = 1 if any_term(full, DISASTER_TERMS) else 0
    signals["natural_process_or_disaster"] = disaster

    n_words = len((rec.get("description") or "").split())
    long_desc = 1 if n_words >= 50 else 0
    signals["long_description_available"] = long_desc
    signals["description_word_count"] = n_words

    th_hit = any_term(title, TALKING_HEAD_TITLE) or any_term(desc, TALKING_HEAD_DESC)
    talking_head = 1 if th_hit else 0
    signals["talking_head_dominant"] = talking_head
    signals["talking_head_evidence"] = th_hit

    ne_hit = any_term(title_kw, NON_EARTH_TITLE) or any_pattern(desc, NON_EARTH_DESC_PATTERNS)
    if ne_hit and any_pattern(full, EARTH_RESCUE):
        ne_hit = None
    non_earth = 1 if ne_hit else 0
    signals["non_earth_topic"] = non_earth
    signals["non_earth_evidence"] = ne_hit

    rights_hit = any_pattern(full, RIGHTS_PATTERNS)
    rights = 1 if rights_hit else 0
    signals["third_party_rights_warning"] = rights
    signals["rights_evidence"] = rights_hit

    # Plan section 12 formula; caption + asset terms unknown until enrichment.
    text_score = (
        3 * overhead
        + 2 * earth_sci
        + 2 * disaster
        + 1 * long_desc
        - 3 * talking_head
        - 4 * non_earth
        - 5 * rights
    )
    signals["text_score"] = text_score

    # Bucketing before enrichment. Max still to come is +4 (caption +3, asset +1),
    # so text_score >= 3 with an overhead signal can still reach the download
    # threshold of 7; require overhead view since that is the core requirement.
    if rights:
        bucket = "review_rights"
    elif talking_head or non_earth:
        bucket = "reject"
    elif overhead and text_score >= 5 and n_words >= 20:
        bucket = "pass"
    elif overhead and text_score >= 3:
        bucket = "pass_borderline"  # includes weak-text (<20 words) hits
    elif text_score >= 4:
        bucket = "review"  # earthy but no overhead evidence in text
    else:
        bucket = "reject"
    signals["text_bucket"] = bucket

    rec["signals"] = signals
    return rec


def main() -> None:
    src = CACHE / "search_raw.jsonl"
    out = CACHE / "scored.jsonl"
    buckets = Counter()
    n = 0
    with src.open(encoding="utf-8") as f, out.open("w", encoding="utf-8") as g:
        for line in f:
            rec = score_record(json.loads(line))
            buckets[rec["signals"]["text_bucket"]] += 1
            g.write(json.dumps(rec, ensure_ascii=False) + "\n")
            n += 1
    print(f"scored {n} records -> {out}")
    for b, c in buckets.most_common():
        print(f"  {b:20s} {c}")


if __name__ == "__main__":
    main()
