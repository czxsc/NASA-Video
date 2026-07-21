"""Print full records for nasa_ids or title substrings given on argv."""
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
needle = sys.argv[1].lower()
limit = int(sys.argv[2]) if len(sys.argv) > 2 else 5
n = 0
for line in (ROOT / "cache" / "scored.jsonl").open(encoding="utf-8"):
    r = json.loads(line)
    if needle in r["nasa_id"].lower() or needle in (r["title"] or "").lower():
        print(json.dumps({k: r[k] for k in ("nasa_id", "title", "description", "keywords", "center")},
                         ensure_ascii=False, indent=2)[:1500])
        print("-" * 80)
        n += 1
        if n >= limit:
            break
