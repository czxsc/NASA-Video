# Rights Review Report

Generated: 2026-07-21
Scope: NASA Image and Video Library, videos only.

## Summary
- All 33 downloaded/usable sample videos are official NASA media,
  covered by the NASA Media Usage Guidelines (no page-specific restriction found).
- Candidates carrying a third-party rights warning (licensed music, stock
  footage, "courtesy of", external agency credit, etc.): 3 in
  candidates_all.jsonl, 12 in the visual-screening reject pool.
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
