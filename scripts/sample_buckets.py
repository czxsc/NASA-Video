"""Print a random sample of titles per text-scoring bucket for manual sanity checks."""
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
recs = [json.loads(l) for l in (ROOT / "cache" / "scored.jsonl").open(encoding="utf-8")]
random.seed(int(sys.argv[1]) if len(sys.argv) > 1 else 7)

for b in ["pass", "pass_borderline", "review", "review_rights", "reject"]:
    sub = [r for r in recs if r["signals"]["text_bucket"] == b]
    print(f"=== {b} ({len(sub)}) ===")
    for r in random.sample(sub, min(15, len(sub))):
        s = r["signals"]
        extra = ""
        if s["talking_head_dominant"]:
            extra += f"  TH={s['talking_head_evidence']}"
        if s["non_earth_topic"]:
            extra += f"  NE={s['non_earth_evidence']}"
        print(f"  [{s['text_score']:+d}] {r['title'][:95]!r}{extra}")
    print()
