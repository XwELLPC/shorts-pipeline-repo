import json, subprocess, sys
from pathlib import Path

SCRATCH = Path(r"C:\Users\premc\.gemini\antigravity\brain\009f6489-8ee6-4695-973f-0deb4f4ec8a3\scratch")
SHORTS = Path(r"C:\Users\premc\Videos\Shorts")
WORK_DIR = SHORTS / "work_v5_safe"
sys.path.insert(0, str(SCRATCH))
import viral_shorts_pipeline_v9 as v9
import render_kai_finale_v5 as rk

# 1. Re-render C2 cleanly without upward compressor background noise lift
seg_c2 = WORK_DIR / "segs" / "seg_c2.mp4"
rk.render_segment(
    WORK_DIR / "raw_station_22591_22645.mp4",
    ss=0.0, dur=53.0, mode="split", out_seg=seg_c2,
    zoom_windows=[(17.8, 21.0), (35.2, 42.5)],
    use_compressor=False,
)
rk.finalize_short(
    [seg_c2],
    rk.WORDS_C2,
    WORK_DIR / "banner_c2_hero.png",
    WORK_DIR / "banner_c2_slim.png",
    [(100, SCRATCH / "sfx_whoosh.wav", 0.35), (17900, SCRATCH / "sfx_boom.wav", 0.40)],
    SHORTS / "v5_kai_finale_c2_22591s-22644s.mp4",
    sub_y=1420,
)

# 2. Extract QA frames + full ffprobe + updated copyright check across all 3 rendered Shorts!
vtt = v9.parse_vtt_events(SCRATCH / "kai_finale.en.vtt")
for tag, mp4_name, times in [
    ("c2", "v5_kai_finale_c2_22591s-22644s.mp4", [1.5, 19.0, 41.0]),
    ("c3", "v5_kai_finale_c3_25545s-26681s.mp4", [1.5, 8.5, 16.0, 31.0]),
]:
    mp4 = SHORTS / mp4_name
    for ts in times:
        out = WORK_DIR / f"_qa_{tag}_{ts:.1f}s.jpg"
        subprocess.run([v9.FFMPEG, "-y", "-ss", str(ts), "-i", str(mp4), "-vframes", "1", "-q:v", "2", str(out)], capture_output=True)

print("\n=== FINAL PRODUCTION QA ACROSS ALL 3 SHORTS ===")
for mp4_name in [
    "v5_kai_finale_c1_19260s-19303s.mp4",
    "v5_kai_finale_c2_22591s-22644s.mp4",
    "v5_kai_finale_c3_25545s-26681s.mp4",
]:
    mp4 = SHORTS / mp4_name
    info = json.loads(subprocess.check_output([v9.FFPROBE, "-v", "quiet", "-print_format", "json", "-show_format", "-show_streams", str(mp4)], text=True))
    dur = float(info["format"]["duration"])
    vs = [s for s in info["streams"] if s["codec_type"] == "video"][0]
    aus = [s for s in info["streams"] if s["codec_type"] == "audio"][0]
    safety = v9.audit_copyright_safety(mp4)
    mb = mp4.stat().st_size / 1_048_576
    print(f"{mp4.name} | {mb:.1f}MB | {dur:.2f}s | {vs['width']}x{vs['height']}@{vs['r_frame_rate']} st=({vs['start_time']},{aus['start_time']}) | safety={safety}")
