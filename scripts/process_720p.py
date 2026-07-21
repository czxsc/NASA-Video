"""Part 2 stage 2: transcode downloaded originals to the plan 6.1 spec
(1280x720 H.264 mp4, AAC audio when present, faststart) and validate with
ffprobe. Results go to cache/probe_results.json; ffmpeg output to logs/ffmpeg.log."""

import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "processed_720p" / "nasa_image_video_library"
PROC.mkdir(parents=True, exist_ok=True)
LOG = (ROOT / "logs" / "ffmpeg.log").open("a", encoding="utf-8")

VF = "scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:(ow-iw)/2:(oh-ih)/2"


def probe(path: Path) -> dict:
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "stream=codec_type,codec_name,width,height,r_frame_rate:format=duration",
         "-of", "json", str(path)],
        capture_output=True, text=True)
    try:
        data = json.loads(r.stdout)
    except json.JSONDecodeError:
        return {}
    out = {"duration": float(data.get("format", {}).get("duration") or 0)}
    for s in data.get("streams", []):
        if s.get("codec_type") == "video" and "video_codec" not in out:
            out.update(video_codec=s.get("codec_name"), width=s.get("width"),
                       height=s.get("height"), fps=s.get("r_frame_rate"))
        if s.get("codec_type") == "audio":
            out["audio"] = True
    out.setdefault("audio", False)
    return out


def main() -> None:
    sel = json.loads((ROOT / "cache" / "sample_selection.json").read_text(encoding="utf-8"))
    results = {}
    for item in sel["selection"]:
        src = ROOT / item["original_path"]
        base = src.stem.replace("_original", "")
        dst = PROC / f"{base}_720p.mp4"
        p_src = probe(src)
        if not p_src.get("video_codec"):
            LOG.write(f"BAD-SOURCE {src}\n")
            continue
        if not dst.exists():
            audio_args = ["-c:a", "aac", "-b:a", "128k"] if p_src["audio"] else ["-an"]
            cmd = ["ffmpeg", "-y", "-v", "error", "-i", str(src), "-vf", VF,
                   "-c:v", "libx264", "-preset", "medium", "-crf", "20",
                   *audio_args, "-movflags", "+faststart", str(dst)]
            r = subprocess.run(cmd, capture_output=True, text=True)
            LOG.write(f"TRANSCODE {src.name}: rc={r.returncode} {r.stderr[:300]}\n")
            if r.returncode != 0:
                continue
        p_dst = probe(dst)
        ok = (p_dst.get("video_codec") == "h264" and p_dst.get("width") == 1280
              and p_dst.get("height") == 720 and p_dst.get("duration", 0) >= 10)
        results[item["media_id"]] = {
            "original": p_src, "processed": p_dst,
            "processed_path": str(dst.relative_to(ROOT)).replace("\\", "/"),
            "validation_pass": ok,
        }
        print(f"[720p] {base[:60]} -> {'PASS' if ok else 'FAIL'}", flush=True)
    (ROOT / "cache" / "probe_results.json").write_text(
        json.dumps(results, indent=1), encoding="utf-8")
    n_ok = sum(1 for v in results.values() if v["validation_pass"])
    print(f"{n_ok}/{len(results)} passed validation")


if __name__ == "__main__":
    main()
