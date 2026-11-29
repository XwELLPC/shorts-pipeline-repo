import subprocess, sys
from pathlib import Path

SCRATCH = Path(r"C:\Users\premc\.gemini\antigravity\brain\009f6489-8ee6-4695-973f-0deb4f4ec8a3\scratch")
SHORTS = Path(r"C:\Users\premc\Videos\Shorts")
WORK_DIR = SHORTS / "work_v5_safe"
SEG_DIR = WORK_DIR / "segs"
sys.path.insert(0, str(SCRATCH))
import viral_shorts_pipeline_v9 as v9
import render_kai_finale_v5 as rk

whoosh = SCRATCH / "sfx_whoosh.wav"
boom = SCRATCH / "sfx_boom.wav"

# 1. Re-finalize C1 & C2 reusing existing seg_c1.mp4 / seg_c2.mp4 with fixed 'S***' subtitle mapping!
rk.finalize_short(
    [SEG_DIR / "seg_c1.mp4"],
    rk.WORDS_C1,
    WORK_DIR / "banner_c1_hero.png",
    WORK_DIR / "banner_c1_slim.png",
    [(100, whoosh, 0.35), (24050, boom, 0.45)],
    SHORTS / "v5_kai_finale_c1_19260s-19303s.mp4",
    sub_y=1420,
)
rk.finalize_short(
    [SEG_DIR / "seg_c2.mp4"],
    rk.WORDS_C2,
    WORK_DIR / "banner_c2_hero.png",
    WORK_DIR / "banner_c2_slim.png",
    [(100, whoosh, 0.35), (17900, boom, 0.40)],
    SHORTS / "v5_kai_finale_c2_22591s-22644s.mp4",
    sub_y=1420,
)

# 2. Re-cut only seg_c3_2 (starting cleanly at 9.8s fullcam forehead slap!) & re-finalize C3
d0 = rk.ffprobe_duration(SEG_DIR / "seg_c3_0.mp4")
d1 = rk.ffprobe_duration(SEG_DIR / "seg_c3_1.mp4")
d2 = rk.render_segment(WORK_DIR / "raw_5end_pt1_26597_26622.mp4", ss=9.8, dur=9.0, mode="fullcam", out_seg=SEG_DIR / "seg_c3_2.mp4", zoom_windows=[(3.0, 5.8)])
d3 = rk.ffprobe_duration(SEG_DIR / "seg_c3_3.mp4")
d4 = rk.ffprobe_duration(SEG_DIR / "seg_c3_4.mp4")
o1 = d0
o2 = o1 + d1
o3 = o2 + d2
o4 = o3 + d3
words_c3 = rk.build_c3_words(o1, o2, o3, o4)
rk.finalize_short(
    [SEG_DIR / f"seg_c3_{i}.mp4" for i in range(5)],
    words_c3,
    WORK_DIR / "banner_c3_hero.png",
    WORK_DIR / "banner_c3_slim.png",
    [
        (100, whoosh, 0.35),
        (int(o1 * 1000), whoosh, 0.40),
        (int(o2 * 1000), boom, 0.55),
        (int(o3 * 1000), whoosh, 0.40),
        (int(o4 * 1000), whoosh, 0.35),
    ],
    SHORTS / "v5_kai_finale_c3_25545s-26681s.mp4",
    sub_y=1410,
)

# Extract targeted QA frames verifying 'S***' + clean fullcam switch at 16s
subprocess.run([v9.FFMPEG, "-y", "-ss", "41.0", "-i", str(SHORTS / "v5_kai_finale_c2_22591s-22644s.mp4"), "-vframes", "1", "-q:v", "2", str(WORK_DIR / "_qa_c2_41.0s_v2.jpg")], capture_output=True)
subprocess.run([v9.FFMPEG, "-y", "-ss", "16.0", "-i", str(SHORTS / "v5_kai_finale_c3_25545s-26681s.mp4"), "-vframes", "1", "-q:v", "2", str(WORK_DIR / "_qa_c3_16.0s_v2.jpg")], capture_output=True)
subprocess.run([v9.FFMPEG, "-y", "-ss", "20.0", "-i", str(SHORTS / "v5_kai_finale_c3_25545s-26681s.mp4"), "-vframes", "1", "-q:v", "2", str(WORK_DIR / "_qa_c3_20.0s_v2.jpg")], capture_output=True)
print("FAST PATCH RE-FINALIZE DONE!")
