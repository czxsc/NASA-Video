import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
sel = json.load((ROOT / "cache" / "sample_selection.json").open(encoding="utf-8"))
cands = {json.loads(l)["media_id"]: json.loads(l)
         for l in (ROOT / "metadata" / "candidates_all.jsonl").open(encoding="utf-8")}
for s in sel["selection"]:
    c = cands[s["media_id"]]
    print(f"{c['download_score']:>2} | {', '.join(c['topics'][:4]):<44} | {c['video_title'][:80]}")
