# NASA Image and Video Library (videos) - Sample Download Report

Generated: 2026-07-19
Assignment scope: VIDEOS ONLY from images.nasa.gov (teammates cover images / SVS / NOAA).

## Download Summary
- Candidate pool (candidates_all.jsonl): 208 (download bucket: 169, manual review: 39)
- Sample videos downloaded: 34
- Usable after 720p processing + validation: 33
- Total usable sample duration: 1.46 h (5245 s)
- Videos with official caption (.vtt/.srt) narration: 31/33
- Videos with description-only narration: 2/33
- Failed / fallback download attempts logged: 0
- Images downloaded: 0 (not in scope for this assignment)

## Duration by source
- nasa_image_video_library: 1.46 h (sample)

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
