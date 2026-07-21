# EarthOverhead-200h - NASA Image and Video Library (videos) Sample Package

Governing spec: [`earth_overhead_video_download_plan.md`](earth_overhead_video_download_plan.md) - treat that
file as the authoritative task definition; this README describes what this package delivers against it.

## Purpose

Part of the `EarthOverhead-200h` dataset: Earth-overhead-view video paired with official narration/description
text, collected for academic research training Earth / Urban / Climate world models. This package is the
**videos-only** slice of that dataset, sourced from the NASA Image and Video Library. Images, NASA SVS, and
NOAA Earth from Orbit are out of scope for this work item; accordingly `metadata/downloaded_images.jsonl` and
`reports/image_report.csv` are intentionally empty/header-only, and `images/` (per the plan's target directory
layout) is not populated here.

## Data source

NASA Image and Video Library - browse at `images.nasa.gov`, crawled via the public search/asset/metadata/
captions API at `images-api.nasa.gov`. Only official NASA pages/assets were used; no YouTube, BBC, National
Geographic, Discovery, or Netflix content was sourced.

## Download date

**2026-07-18** - when the 34 raw video assets in `raw/videos/nasa_image_video_library/` were fetched (see the
`download_date` field on every record in `metadata/downloaded_videos.jsonl`, and `logs/download.log`). The
metadata/report files in this package were last regenerated 2026-07-21; that rebuild only reprocessed existing
downloads (bug fixes, added reports) and did not re-fetch or change any video.

## Number of videos

34 downloaded, **33 usable** after 720p transcode + validation. 1 download (a near-duplicate "sahara-map" cut
of a video already in the sample) was excluded as a dedup decision - see `logs/error.log`.

## Total duration

**1.46 h (5,245 s)** across the 33 usable videos. The plan's >=200 h target is a project-level target across
all three sources (NOAA / SVS / NASA Image and Video Library); this sample is a coverage proof-of-concept, not
the final volume delivery.

## Preprocessing performed

Every original download was transcoded with ffmpeg to the plan's section 6.1 spec:

```text
scale to 1280x720, aspect-preserving, padded (scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:(ow-iw)/2:(oh-ih)/2)
video codec: H.264 (libx264, preset medium, crf 20)
audio codec: AAC 128k when the source has audio; no audio track otherwise
container: mp4 with faststart
```

Every processed file was then validated with `ffprobe` (h264 / 1280x720 / mp4 container / duration >= 10 s) -
see `metadata_validation_report.csv` (33/33 PASS) and `logs/ffmpeg.log` for the full per-video record.
Official `.srt`/`.vtt` captions were cleaned (timestamps/HTML/noise cues stripped) into plain-text narrations
in `transcripts/nasa_image_video_library/txt/`; where a video's only caption track was NASA NIL's
silent-visualization placeholder ("[video with no audio content]"), narration instead falls back to a rewritten
`official_description` (25/33 caption-derived, 8/33 description-derived - see `reports/download_report.md`).

## Folder descriptions

```text
README.md                          this file

raw/videos/nasa_image_video_library/     34 original downloads (pre-transcode)
processed_720p/nasa_image_video_library/ 33 usable 1280x720 H.264 mp4s (ffprobe-validated)
transcripts/nasa_image_video_library/    official .srt/.vtt captions (34) + cleaned txt/ narrations (25)

metadata/
  candidates_all.jsonl        208 scored candidates (169 download bucket, 39 manual review)
  downloaded_videos.jsonl     33 usable videos, full schema per plan section 8.1
  downloaded_images.jsonl     empty (images out of scope)
  downloaded_all.jsonl        33 records (videos only, mirrors downloaded_videos.jsonl)
  rejected_all.jsonl          147 candidates dropped at visual-screening, before scoring
  manual_review_all.csv       39 rows needing human rights/quality review
  dataset_statistics.json     aggregate counts/duration/topic stats for this sample

reports/
  download_report.md          download/usable counts, duration, topic + caption coverage
  rights_review_report.md     rights-warning screening summary
  duration_report.csv         per-video duration/source/topic
  image_report.csv            header-only (images out of scope)

logs/
  crawl.log        per-query candidate counts from the NASA Image and Video Library API crawl
  download.log     per-video download outcome (OK/FAIL)
  ffmpeg.log       per-video transcode outcome (rc=0/nonzero)
  error.log        error summary for this run (0 failures) + note on the omitted image_process.log

scripts/            15 scripts: crawl/score/screen candidates -> download -> transcode -> build deliverables -> validate
metadata_validation_report.csv   per-video PASS/FAIL against the plan's required-field + format checks
download_report.md, folder_tree.txt, folder_tree.png, file_structure_check.md   copies/screenshots at repo root
```

## Licensing / NASA attribution

All 33 downloaded videos are official NASA media, credited per-record via the `credit` field (e.g.
"NASA/GSFC") and covered by the [NASA Media Usage Guidelines](https://www.nasa.gov/nasa-brand-center/images-and-media/);
no page-specific restriction was found on any downloaded item (`rights_notice` field). Every record also keeps
`source_url`, `asset_original_url`, and `download_date` for provenance.

3 candidates in the scored pool and 12 in the pre-scoring reject pool carry a third-party rights warning
(licensed music, stock footage, external-agency credit, etc.) and were **not** downloaded - they are held in
`metadata/manual_review_all.csv` / `metadata/rejected_all.jsonl` pending manual clearance. See
`reports/rights_review_report.md` for the full rights-review summary.

NASA/NOAA branding and media may be used and credited, but must not be presented in a way that implies NASA/NOAA
endorsement of this research.

## Additional sample details

- Candidate pool: 208 scored candidates (169 in the download bucket, 39 routed to manual review) out of
  355 total screened; 147 were dropped at the visual-screening stage before scoring (`metadata/rejected_all.jsonl`).
- Topic coverage: all 18 plan section-3.1 topics matched in this library are represented (satellite,
  precipitation, hurricane, severe_weather, ocean, climate, land_vegetation, iss_earth_view, clouds,
  earth_visualization, flood, ice_snow, aerosol_air_quality, wildfire, volcano, dust, urban, night_lights).
  Phytoplankton/ocean color has no dedicated downloadable video in this library and is covered by the
  NASA SVS source instead.

## Schema

`metadata/downloaded_videos.jsonl` follows the plan section 8.1 schema exactly, and every record carries
the four required core fields (`video_id`, `video_title`, `official_description`, `reconstructed_narration`)
plus provenance (`source_url`, `asset_original_url`, `credit`, `rights_notice`, `download_date`), processing
metadata (`resolution_original/processed`, `fps`, `duration_sec`, `sha256_original/720p`), and narration
provenance (`narration_source`, `narration_confidence`, `caption_status`). `downloaded_all.jsonl` is the
combined video+image index required by the plan; since images are out of scope it is identical to
`downloaded_videos.jsonl` for this delivery.

## Reproducing this package

Scripts in `scripts/` run in this order:

1. `crawl_nasa_library.py` / `supplement_crawl.py` - crawl the API for Earth-related video candidates
2. `score_candidates.py` - text-based scoring (plan section 12)
3. `make_contact_sheets.py` / `screen_new.py` / `make_reject_sheets.py` / `frame_sample.py` - visual
   screening passes (contact-sheet review, second-pass review of rejects, closer look at borderline items)
4. `enrich_assets.py` / `final_enrich.py` - asset/duration lookups and consolidated verdicts
5. `build_candidates.py` - writes `metadata/candidates_all.jsonl`
6. `download_sample.py` - selects and downloads the topic-covering sample
7. `process_720p.py` - transcodes to the plan 6.1 spec and validates with ffprobe
8. `build_deliverables.py` - writes every file under `metadata/`, `reports/`, plus `download_report.md`,
   `file_structure_check.md`, and the folder-tree screenshot

`validate_dataset.py` (candidate-pool sanity + section-3.1 topic coverage + final-deliverable spot-check)
and `preview_montage.py` (tile-montage preview images) are read-only QA/reporting utilities, run after
the pipeline above to check the output before delivery.
