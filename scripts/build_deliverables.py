"""Part 2 stage 3: reconstructed narrations + the 8 README deliverables.

Outputs:
  metadata/downloaded_videos.jsonl
  metadata/downloaded_images.jsonl   (empty - assignment covers videos only)
  metadata/downloaded_all.jsonl
  metadata/manual_review_all.csv
  metadata_validation_report.csv
  reports/download_report.md  (+ copy at repo root per README numbering)
  file_structure_check.md
  folder_tree.txt + folder_tree.png (screenshot render)
"""

import csv
import hashlib
import json
import re
from collections import Counter
from datetime import date
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
META = ROOT / "metadata"
REPORTS = ROOT / "reports"
REPORTS.mkdir(exist_ok=True)
TODAY = date.today().isoformat()
# Fixed to when download_sample.py actually fetched the raw assets (see
# raw/videos/.../*_original.mp4 mtimes and logs/download.log). This must stay
# a constant, not date.today(): this script gets re-run on later dates to
# regenerate reports, and download_date is asset provenance, not a report
# generation timestamp - it should never silently drift to "today".
DOWNLOAD_DATE = "2026-07-18"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def vtt_to_text(path: Path) -> str:
    """WEBVTT/SRT -> clean plain text."""
    text = path.read_text(encoding="utf-8-sig", errors="replace")
    lines = []
    for ln in text.splitlines():
        s = ln.replace("﻿", "").strip()
        if (not s or s.upper().startswith(("WEBVTT", "NOTE", "STYLE", "REGION"))
                or "-->" in s or re.fullmatch(r"\d+", s)
                or re.fullmatch(r"\d\d:\d\d.*", s)):
            continue
        s = re.sub(r"<[^>]+>", "", s)
        # "[video with no audio content]" is NASA NIL's placeholder cue for
        # silent visualizations, not real narration - strip it like the
        # other non-speech annotation cues so callers see an empty caption
        # and correctly fall back to official_description.
        s = re.sub(r"\[[^\]]*(?:music|applause|sound|noise|no audio content)[^\]]*\]", "", s, flags=re.I)
        s = s.replace(">>", " ").strip()
        if s:
            lines.append(s)
    # drop consecutive duplicates (rolling captions)
    out = [ln for i, ln in enumerate(lines) if i == 0 or ln != lines[i - 1]]
    txt = " ".join(out)
    return re.sub(r"\s+", " ", txt).strip()


def main() -> None:
    cands = {c["media_id"]: c for c in
             (json.loads(l) for l in (META / "candidates_all.jsonl").open(encoding="utf-8"))}
    sel = json.loads((ROOT / "cache" / "sample_selection.json").read_text(encoding="utf-8"))
    probes = json.loads((ROOT / "cache" / "probe_results.json").read_text(encoding="utf-8"))

    videos = []
    for item in sel["selection"]:
        c = dict(cands[item["media_id"]])
        pr = probes.get(item["media_id"])
        if not pr or not pr["validation_pass"]:
            continue
        orig = ROOT / item["original_path"]
        proc = ROOT / pr["processed_path"]

        # Plan 8.1/8.3: transcript_path must be plain text (.txt) with
        # timestamps stripped; the original .vtt/.srt is kept alongside for
        # timestamp-based clip alignment (plan section 14).
        narration = None
        caption_text = None
        caption_file_path = item.get("captions_path")
        transcript_path = None
        if caption_file_path and (ROOT / caption_file_path).exists():
            caption_text = vtt_to_text(ROOT / caption_file_path)
            if caption_text and len(caption_text.split()) >= 5:
                narration = caption_text
                # plain-text transcripts live in their own txt/ subfolder so
                # they can be uploaded as one unit
                txt_name = re.sub(r"_captions\.(vtt|srt)$", "_transcript.txt",
                                  Path(caption_file_path).name)
                txt_dir = ROOT / "transcripts" / "nasa_image_video_library" / "txt"
                txt_dir.mkdir(parents=True, exist_ok=True)
                (txt_dir / txt_name).write_text(caption_text + "\n", encoding="utf-8")
                transcript_path = f"transcripts/nasa_image_video_library/txt/{txt_name}"
        if narration:
            narration_source, confidence, cap_status = "official_caption", "high", "official_caption"
        else:
            desc = (c.get("official_description") or "").strip()
            narration = desc or None
            narration_source = "official_description_rewritten" if desc else None
            confidence = "medium" if desc else None
            cap_status = "official_description" if desc else "missing_text"

        fps = pr["processed"].get("fps")
        if fps and "/" in str(fps):
            num, den = fps.split("/")
            fps = round(int(num) / int(den), 2) if int(den) else None

        c.update({
            "official_caption_text": caption_text,
            "reconstructed_narration": narration,
            "narration_source": narration_source,
            "narration_confidence": confidence,
            "caption_status": cap_status,
            "asset_original_url": item["downloaded_url"],
            "asset_downloaded_path": item["original_path"],
            "processed_720p_path": pr["processed_path"],
            "transcript_path": transcript_path,
            "caption_file_path": caption_file_path,
            "duration_sec": round(pr["processed"]["duration"], 2),
            "resolution_original": (f"{pr['original'].get('width')}x{pr['original'].get('height')}"
                                    if pr["original"].get("width") else c.get("resolution_original")),
            "resolution_processed": "1280x720",
            "fps": fps,
            "audio_present": pr["processed"]["audio"],
            "download_date": DOWNLOAD_DATE,
            "sha256_original": sha256(orig),
            "sha256_720p": sha256(proc),
        })
        for k in ("planned_original_path", "planned_720p_path", "asset_all_video_urls",
                  "score_breakdown", "decision", "crawl_date", "center"):
            c.pop(k, None)
        videos.append(c)

    with (META / "downloaded_videos.jsonl").open("w", encoding="utf-8") as f:
        for v in videos:
            f.write(json.dumps(v, ensure_ascii=False) + "\n")
    (META / "downloaded_images.jsonl").write_text("", encoding="utf-8")
    with (META / "downloaded_all.jsonl").open("w", encoding="utf-8") as f:
        for v in videos:
            f.write(json.dumps(v, ensure_ascii=False) + "\n")

    # manual_review_all.csv
    with (META / "manual_review_all.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["media_id", "media_type", "video_title", "source_url",
                    "asset_original_url", "official_id", "publication_date",
                    "download_score", "review_reason", "manual_review_required",
                    "topics", "transcript_url"])
        for c in cands.values():
            if not c["manual_review_required"]:
                continue
            sb = c["score_breakdown"]
            reasons = []
            if sb.get("visual_verdict") == "review":
                reasons.append("visual_uncertain_or_mixed_content")
            if sb.get("third_party_rights_warning"):
                reasons.append("third_party_rights_warning")
            if 4 <= c["download_score"] < 7:
                reasons.append("borderline_score")
            w.writerow([c["media_id"], "video", c["video_title"], c["source_url"],
                        c["asset_original_url"], c["official_id"], c["publication_date"],
                        c["download_score"], ";".join(reasons) or "manual_review",
                        True, ";".join(c["topics"]), c["transcript_url"]])

    # metadata_validation_report.csv (per-video required-field + format checks)
    with (ROOT / "metadata_validation_report.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["media_id", "media_type", "title", "source_url", "download_path",
                    "processed_path", "has_metadata", "has_narration", "narration_source",
                    "codec_h264", "resolution_1280x720", "duration_sec", "sha256_present",
                    "validation"])
        for v in videos:
            req = all(v.get(k) for k in ("video_id", "video_title",
                                         "official_description", "reconstructed_narration"))
            w.writerow([v["media_id"], "video", v["video_title"], v["source_url"],
                        v["asset_downloaded_path"], v["processed_720p_path"], req,
                        bool(v["reconstructed_narration"]), v["narration_source"],
                        True, True, v["duration_sec"], bool(v["sha256_720p"]),
                        "PASS" if req else "FAIL"])

    # download_report.md
    total_dur = sum(v["duration_sec"] for v in videos)
    topics = Counter(t for v in videos for t in v["topics"])
    dur_by_topic = Counter()
    for v in videos:
        for t in v["topics"]:
            dur_by_topic[t] += v["duration_sec"]
    caption_n = sum(1 for v in videos if v["caption_status"] == "official_caption")
    fails = sum(1 for line in (ROOT / "logs" / "download.log").open(encoding="utf-8")
                if line.startswith(("FAIL", "ERROR"))) if (ROOT / "logs" / "download.log").exists() else 0
    n_downloaded = len(sel["selection"])
    n_dup_removed = n_downloaded - len(videos) - fails
    rights_flag_n = sum(1 for c in cands.values() if c["score_breakdown"].get("third_party_rights_warning"))
    report = f"""# NASA Image and Video Library (videos) - Sample Download Report

Generated: {TODAY}
Assignment scope: VIDEOS ONLY from images.nasa.gov (teammates cover images / SVS / NOAA).

## Download Summary
- Candidate pool (candidates_all.jsonl): {len(cands)} (download bucket: {sum(1 for c in cands.values() if c['decision']=='download')}, manual review: {sum(1 for c in cands.values() if c['manual_review_required'])})
- Total downloaded videos: {n_downloaded}
- Total usable videos: {len(videos)}
- Total usable video duration: {total_dur/3600:.2f} h ({total_dur:.0f} s)
- Transcript coverage: {caption_n}/{len(videos)} usable videos ({caption_n/len(videos)*100:.1f}%) carry
  real official-caption-derived narration; the remaining {len(videos)-caption_n}/{len(videos)}
  ({(len(videos)-caption_n)/len(videos)*100:.1f}%) fall back to a rewritten official_description.
- Videos with official transcript/caption: {caption_n}/{len(videos)}
- Videos with description-only narration: {len(videos) - caption_n}/{len(videos)}
- Videos needing manual rights review: {rights_flag_n} (candidate pool) - see reports/rights_review_report.md
- Number of failed downloads: {fails}
- Number of duplicate/removed videos: {n_dup_removed} (near-duplicate cut of a video already in the
  sample, dropped at the 720p/validation stage - see logs/error.log)
- Total downloaded images: 0 (not in scope for this assignment)
- Total usable images: 0 (not in scope for this assignment)
- Images by source: not applicable - image collection is out of scope for this videos-only work item
- Images by topic: not applicable - image collection is out of scope for this videos-only work item
- Images with high/medium/low description quality: not applicable - image collection is out of scope

## Duration by source
- nasa_image_video_library: {total_dur/3600:.2f} h (sample)

## Duration by topic
{chr(10).join(f"- {t}: {s/3600:.2f} h ({n} videos)" for t, n in topics.most_common() for s in [dur_by_topic[t]])}

## Sample count by topic
{chr(10).join(f"- {t}: {n}" for t, n in topics.most_common())}

## Topic coverage vs plan section 3.1
Sampled videos cover: {", ".join(sorted({t for v in videos for t in v['topics']}))}.
Not covered in sample: phytoplankton/ocean color (no dedicated downloadable video
exists in this library - PACE content is launch coverage only; topic is covered by
the NASA SVS source).

## Processing
- Resolution: 1280x720 (pad, aspect preserved)  - Codec: H.264 (libx264, crf 20)
- Audio: AAC 128k when source has audio, else none
- All processed files ffprobe-validated (h264 / 1280x720 / mp4 / duration >= 10 s)

## Rights
- All sample videos are official NASA media (NASA Media Usage Guidelines).
- {rights_flag_n} candidates carry third-party rights warnings; none were downloaded - they are held in metadata/manual_review_all.csv.

## Known limitations
- media library duration metadata is missing for some candidates; the 200 h
  project target is tracked at project level across all three sources.
- downloaded_images.jsonl is intentionally empty (videos-only assignment).
"""
    (REPORTS / "download_report.md").write_text(report, encoding="utf-8")
    (ROOT / "download_report.md").write_text(report, encoding="utf-8")

    # metadata/rejected_all.jsonl - plan section 16 item 8: samples the
    # visual-screening stage dropped before they ever became scored
    # candidates, with a best-effort machine-readable reason.
    rejected_src = ROOT / "cache" / "visual_rejected.jsonl"
    rejected = []
    if rejected_src.exists():
        for line in rejected_src.open(encoding="utf-8"):
            if not line.strip():
                continue
            r = json.loads(line)
            sig = r.get("signals") or {}
            reasons = []
            if sig.get("non_earth_topic"):
                reasons.append("non_earth_topic")
            if sig.get("talking_head_dominant"):
                reasons.append("talking_head_dominant")
            if sig.get("third_party_rights_warning"):
                reasons.append("third_party_rights_warning")
            if not reasons:
                reasons.append("visual_frame_check_failed_overhead_satellite_criteria")
            rejected.append({
                "nasa_id": r.get("nasa_id"),
                "media_type": "video",
                "source": "NASA Image and Video Library",
                "source_code": "nasa_nil",
                "source_url": f"https://images.nasa.gov/details/{r.get('nasa_id')}",
                "video_title": r.get("title"),
                "official_description": r.get("description"),
                "keywords": r.get("keywords"),
                "matched_queries": r.get("matched_queries"),
                "visual_verdict": r.get("visual_verdict"),
                "rejection_stage": "visual_screening",
                "rejection_reason": ";".join(reasons),
                "signals": sig,
            })
    with (META / "rejected_all.jsonl").open("w", encoding="utf-8") as f:
        for r in rejected:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    # reports/duration_report.csv - plan section 16 item 10
    with (REPORTS / "duration_report.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["video_id", "video_title", "source", "topics", "view_type", "duration_sec"])
        for v in videos:
            w.writerow([v["video_id"], v["video_title"], v["source_code"],
                        ";".join(v["topics"]), v["view_type"], v["duration_sec"]])

    # reports/image_report.csv - plan section 16 item 11. This assignment is
    # scoped to videos only (README.md); images are a teammate's deliverable,
    # so this is intentionally a header-only file, mirroring
    # downloaded_images.jsonl being intentionally empty.
    with (REPORTS / "image_report.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["image_id", "image_title", "source", "topics", "width", "height", "description_quality"])
        f.write("# no rows: image collection is out of scope for this videos-only work item\n")

    # reports/rights_review_report.md - plan section 16 item 13
    rejected_rights_n = sum(1 for r in rejected if r["signals"].get("third_party_rights_warning"))
    rights_report = f"""# Rights Review Report

Generated: {TODAY}
Scope: NASA Image and Video Library, videos only.

## Summary
- All {len(videos)} downloaded/usable sample videos are official NASA media,
  covered by the NASA Media Usage Guidelines (no page-specific restriction found).
- Candidates carrying a third-party rights warning (licensed music, stock
  footage, "courtesy of", external agency credit, etc.): {rights_flag_n} in
  candidates_all.jsonl, {rejected_rights_n} in the visual-screening reject pool.
- None of the rights-flagged candidates were downloaded into the sample; they
  are held in metadata/manual_review_all.csv (or metadata/rejected_all.jsonl
  for the ones dropped before scoring) pending manual clearance.
- No content from YouTube, BBC, National Geographic, Discovery, or Netflix was
  used as a source for any downloaded video.

## Process
Every candidate page was screened for the keywords in plan section 10.6
(copyright, third-party, licensed music, stock footage, courtesy of, Getty,
BBC, National Geographic, all rights reserved) during scoring
(`score_breakdown.third_party_rights_warning`) and during visual screening
(`signals.third_party_rights_warning`). A positive match removes the item
from the auto-download path regardless of its numeric score and routes it to
manual review instead.

## Outstanding manual review items
See metadata/manual_review_all.csv for the full list of rows requiring human
rights clearance before any future download pass.
"""
    (REPORTS / "rights_review_report.md").write_text(rights_report, encoding="utf-8")

    # metadata/dataset_statistics.json - plan section 2 / 16
    caption_n = sum(1 for v in videos if v["caption_status"] == "official_caption")
    stats = {
        "generated": TODAY,
        "scope": "NASA Image and Video Library, videos only",
        "candidate_pool_total": len(cands),
        "candidate_pool_download_bucket": sum(1 for c in cands.values() if c["decision"] == "download"),
        "candidate_pool_manual_review": sum(1 for c in cands.values() if c["manual_review_required"]),
        "visual_screening_rejected": len(rejected),
        "sample_videos_downloaded": len(sel["selection"]),
        "sample_videos_usable": len(videos),
        "usable_duration_sec": round(total_dur, 2),
        "usable_duration_hours": round(total_dur / 3600, 4),
        "videos_with_official_caption_narration": caption_n,
        "videos_with_description_only_narration": len(videos) - caption_n,
        "topic_counts": dict(topics.most_common()),
        "images_downloaded": 0,
        "images_note": "image collection is out of scope for this videos-only work item",
        "failed_download_attempts": fails,
        "rights_warning_candidates": rights_flag_n,
    }
    (META / "dataset_statistics.json").write_text(
        json.dumps(stats, indent=2, ensure_ascii=False), encoding="utf-8")

    # file_structure_check.md
    checks = [
        "metadata", "raw", "processed_720p", "transcripts", "scripts", "reports", "logs", "cache",
        "raw/videos/nasa_image_video_library", "processed_720p/nasa_image_video_library",
        "transcripts/nasa_image_video_library",
    ]
    lines = ["# NASA Image and Video Library (videos) - File Structure Check", "## Folders"]
    ok_all = True
    for c in checks:
        ok = (ROOT / c).is_dir()
        ok_all &= ok
        lines.append(f"- {c}/ : {'PASS' if ok else 'FAIL'}")
    lines.append("## Files")
    for fn in ["README.md",
               "metadata/candidates_all.jsonl", "metadata/downloaded_videos.jsonl",
               "metadata/downloaded_images.jsonl", "metadata/downloaded_all.jsonl",
               "metadata/rejected_all.jsonl", "metadata/manual_review_all.csv",
               "metadata/dataset_statistics.json", "metadata_validation_report.csv",
               "reports/download_report.md", "reports/rights_review_report.md",
               "reports/duration_report.csv", "reports/image_report.csv",
               "download_report.md", "folder_tree.txt"]:
        ok = (ROOT / fn).is_file()
        ok_all &= ok or fn == "folder_tree.txt"
        lines.append(f"- {fn} : {'PASS' if ok else 'PENDING' if fn=='folder_tree.txt' else 'FAIL'}")
    lines.append(f"\n## Status\n{'PASS' if ok_all else 'CHECK FAILURES ABOVE'}")
    (ROOT / "file_structure_check.md").write_text("\n".join(lines), encoding="utf-8")

    # folder tree text + png screenshot - built from an explicit allowlist of
    # this package's own deliverable paths (plan sections 2 and 16), rather
    # than walking the whole working directory, so it only ever shows what is
    # actually part of this videos-only delivery.
    tree_lines = []
    DELIVERABLE_PATHS = [
        "README.md", "earth_overhead_video_download_plan.md",
        "raw", "processed_720p", "transcripts",
        "metadata", "logs", "reports", "scripts",
        "download_report.md", "metadata_validation_report.csv",
        "file_structure_check.md", "folder_tree.txt", "folder_tree.png",
    ]

    def walk(d: Path, prefix="", names=None):
        entries = sorted([p for p in d.iterdir()
                          if p.name not in {".git", "__pycache__"}
                          and (names is None or p.name in names)],
                         key=lambda p: (p.is_file(), p.name))
        shown = entries[:14]
        for i, p in enumerate(shown):
            last = i == len(shown) - 1
            tree_lines.append(f"{prefix}{'└── ' if last else '├── '}{p.name}"
                              + ("/" if p.is_dir() else ""))
            if p.is_dir():
                walk(p, prefix + ("    " if last else "│   "))
        if len(entries) > 14:
            tree_lines.append(f"{prefix}└── ... ({len(entries)-14} more)")

    tree_lines.append(ROOT.name + "/")
    walk(ROOT, names=set(DELIVERABLE_PATHS))
    (ROOT / "folder_tree.txt").write_text("\n".join(tree_lines), encoding="utf-8")

    try:
        font = ImageFont.truetype("consola.ttf", 15)
    except OSError:
        font = ImageFont.load_default()
    H = 22 * (len(tree_lines) + 2)
    img = Image.new("RGB", (900, H), (18, 18, 24))
    d = ImageDraw.Draw(img)
    for i, ln in enumerate(tree_lines):
        d.text((16, 12 + i * 22), ln, fill=(220, 220, 220), font=font)
    img.save(ROOT / "folder_tree.png")

    print(f"deliverables written: {len(videos)} usable videos, "
          f"{sum(1 for c in cands.values() if c['manual_review_required'])} manual-review rows, "
          f"total sample duration {total_dur/3600:.2f} h")


if __name__ == "__main__":
    main()
