"""Sanity checks on candidates_all.jsonl."""
import json
import sys
from collections import Counter
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
cands = [json.loads(l) for l in (ROOT / "metadata" / "candidates_all.jsonl").open(encoding="utf-8")]
enr = [json.loads(l) for l in (ROOT / "cache" / "enriched.jsonl").open(encoding="utf-8")]

print("enriched total:", len(enr), "verdicts:", Counter(r["visual_verdict"] for r in enr))
print("candidates:", len(cands))
print("manual_review_required:", sum(1 for c in cands if c["manual_review_required"]))
print("visual verdict in candidates:", Counter(c["score_breakdown"]["visual_verdict"] for c in cands))

# caption files sample
for c in cands[:3]:
    print(c["official_id"], "->", c["transcript_url"])
# any candidate with no caption?
no_cap = [c for c in cands if c["caption_status"] != "official_caption"]
print("without official caption:", len(no_cap))
# missing asset url?
print("missing asset url:", sum(1 for c in cands if not c["asset_original_url"]))
# id collisions
ids = Counter(c["media_id"] for c in cands)
print("dup media_ids:", [k for k, v in ids.items() if v > 1])
# ok+review vs candidates discrepancy
okrev = {r["nasa_id"] for r in enr if r["visual_verdict"] != "reject"}
have = {c["official_id"] for c in cands}
print("in shortlist but not candidates:", okrev - have)
