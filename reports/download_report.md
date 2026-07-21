# NASA Image and Video Library (videos) - Sample Download Report

Generated: 2026-07-21
Assignment scope: VIDEOS ONLY from images.nasa.gov (teammates cover images / SVS / NOAA).

## Download Summary
- Candidate pool (candidates_all.jsonl): 208 (download bucket: 169, manual review: 39)
- Total downloaded videos: 34
- Total usable videos: 33
- Total usable video duration: 1.46 h (5245 s)
- Transcript coverage: 25/33 usable videos (75.8%) carry
  real official-caption-derived narration; the remaining 8/33
  (24.2%) fall back to a rewritten official_description.
- Videos with official transcript/caption: 25/33
- Videos with description-only narration: 8/33
- Videos needing manual rights review: 3 (candidate pool) - see reports/rights_review_report.md
- Number of failed downloads: 0
- Number of duplicate/removed videos: 1 (near-duplicate cut of a video already in the
  sample, dropped at the 720p/validation stage - see logs/error.log)
- Total downloaded images: 0 (not in scope for this assignment)
- Total usable images: 0 (not in scope for this assignment)
- Images by source: not applicable - image collection is out of scope for this videos-only work item
- Images by topic: not applicable - image collection is out of scope for this videos-only work item
- Images with high/medium/low description quality: not applicable - image collection is out of scope

## Duration by source
- nasa_image_video_library: 1.46 h (sample)

## Duration by topic
- satellite: 0.88 h (23 videos)
- precipitation: 0.71 h (19 videos)
- hurricane: 0.83 h (18 videos)
- severe_weather: 0.75 h (18 videos)
- ocean: 0.80 h (16 videos)
- climate: 0.72 h (15 videos)
- land_vegetation: 0.51 h (13 videos)
- iss_earth_view: 0.54 h (12 videos)
- clouds: 0.42 h (10 videos)
- earth_visualization: 0.42 h (9 videos)
- flood: 0.35 h (9 videos)
- ice_snow: 0.29 h (7 videos)
- aerosol_air_quality: 0.31 h (7 videos)
- wildfire: 0.17 h (4 videos)
- volcano: 0.16 h (4 videos)
- dust: 0.13 h (3 videos)
- urban: 0.03 h (2 videos)
- night_lights: 0.02 h (1 videos)

## Sample count by topic
- satellite: 23
- precipitation: 19
- hurricane: 18
- severe_weather: 18
- ocean: 16
- climate: 15
- land_vegetation: 13
- iss_earth_view: 12
- clouds: 10
- earth_visualization: 9
- flood: 9
- ice_snow: 7
- aerosol_air_quality: 7
- wildfire: 4
- volcano: 4
- dust: 3
- urban: 2
- night_lights: 1

## Topic coverage vs plan section 3.1
Sampled videos cover: aerosol_air_quality, climate, clouds, dust, earth_visualization, flood, hurricane, ice_snow, iss_earth_view, land_vegetation, night_lights, ocean, precipitation, satellite, severe_weather, urban, volcano, wildfire.
Not covered in sample: phytoplankton/ocean color (no dedicated downloadable video
exists in this library - PACE content is launch coverage only; topic is covered by
the NASA SVS source).

## Processing
- Resolution: 1280x720 (pad, aspect preserved)  - Codec: H.264 (libx264, crf 20)
- Audio: AAC 128k when source has audio, else none
- All processed files ffprobe-validated (h264 / 1280x720 / mp4 / duration >= 10 s)

## Rights
- All sample videos are official NASA media (NASA Media Usage Guidelines).
- 3 candidates carry third-party rights warnings; none were downloaded - they are held in metadata/manual_review_all.csv.

## Known limitations
- media library duration metadata is missing for some candidates; the 200 h
  project target is tracked at project level across all three sources.
- downloaded_images.jsonl is intentionally empty (videos-only assignment).
