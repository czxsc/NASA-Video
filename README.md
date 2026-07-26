# EarthOverhead-200h - NASA Image and Video Library (videos) Sample Package

Videos-only slice of the `EarthOverhead-200h` dataset, sourced from the NASA Image and Video Library
(`images.nasa.gov` / `images-api.nasa.gov`). Images, NASA SVS, and NOAA Earth from Orbit are covered by other
collaborators - see `NASA_image_examples/README_nasa_img.md` and `NASA_SVS_example/README_nasa_SVS.md`.

## Summary

- Downloaded videos: 34, usable after 720p transcode + validation: 33 (1.46 h / 5,245 s)
- Official transcript/caption coverage: 25/33; remaining 8/33 fall back to a rewritten `official_description`
- Failed download/processing records: 0; 1 near-duplicate excluded as a dedup decision (`logs/error.log`)
- Manual rights review flagged (candidate pool, not downloaded): 3
- Validation status: **PASS** (33/33, per `logs/ffmpeg.log` / `reports/download_report.md`)
- The `>=200 h` target is evaluated only after NOAA + NASA SVS + this source are combined

## Contents

- `raw/videos/nasa_image_video_library/`: 34 original downloads
- `processed_720p/nasa_image_video_library/`: 33 usable 1280x720 H.264 mp4s (ffprobe-validated)
- `transcripts/nasa_image_video_library/txt/`: cleaned plain-text narrations (25 caption-derived, 8
  description-derived); raw `.srt`/`.vtt` captions are not included
- `metadata/`: `candidates_all.jsonl`, `downloaded_videos.jsonl`, `downloaded_all.jsonl`, `rejected_all.jsonl`,
  `manual_review_all.csv`, `dataset_statistics.json` (`downloaded_images.jsonl` not included - out of scope)
- `reports/`: `download_report.md`, `rights_review_report.md`, `duration_report.csv` (`image_report.csv` not
  included - out of scope)
- `logs/`: `crawl.log`, `download.log`, `ffmpeg.log`, `error.log`
- `scripts/`: `crawl_nasa_library.py`, `process_720p.py`, `validate_dataset.py` (3 of 15 internal pipeline
  scripts - scoring/screening/build scripts are internal-only and not included)

Root-level copies (`metadata_validation_report.csv`, `folder_tree.txt`/`.png`, `file_structure_check.md`) are
internal working artifacts, not part of this turn-in.

## Licensing

All 33 videos are official NASA media, credited per-record (`credit` field) under the
[NASA Media Usage Guidelines](https://www.nasa.gov/nasa-brand-center/images-and-media/); provenance
(`source_url`, `asset_original_url`, `download_date`) is kept per record. 3 scored + 12 pre-scoring candidates
carry a third-party rights warning and were not downloaded (`metadata/manual_review_all.csv` /
`rejected_all.jsonl`).

## Validation
Every candidate is accounted for: 355 screened = 208 scored (169 download bucket + 39 manual review) + 147
rejected at visual-screening.
