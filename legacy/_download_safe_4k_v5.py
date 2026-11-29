import subprocess, sys
from pathlib import Path

SCRATCH = Path(r"C:\Users\premc\.gemini\antigravity\brain\009f6489-8ee6-4695-973f-0deb4f4ec8a3\scratch")
WORK_DIR = Path(r"C:\Users\premc\Videos\Shorts\work_v5_safe")
WORK_DIR.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(SCRATCH))
import viral_shorts_pipeline_v9 as v9

URL = "https://www.youtube.com/live/dSDUAAr-w_g"

SLICES = [
    ("raw_mansion_19252_19303", 19252, 19303),
    ("raw_station_22591_22645", 22591, 22645),
    ("raw_cal_25548_25581",     25548, 25581),
    ("raw_5end_pt1_26597_26622",26597, 26622),
    ("raw_5end_pt2_26657_26690",26657, 26690),
]

for name, st, et in SLICES:
    out_mp4 = WORK_DIR / f"{name}.mp4"
    if out_mp4.exists() and out_mp4.stat().st_size > 2_000_000:
        print(f"SKIP {out_mp4.name} (already {out_mp4.stat().st_size/1_048_576:.1f} MB)", flush=True)
        continue
    print(f"Downloading 4K60 {name} ({st}s-{et}s)...", flush=True)
    v9.run_cmd([
        "yt-dlp",
        "--cookies-from-browser", "chrome",
        "--download-sections", f"*{st}-{et}",
        "-f", "628+251/315+251/628+140/315+140/401+251/bv*+ba",
        "--merge-output-format", "mp4",
        "-o", str(out_mp4),
        URL,
    ])
    print(f"  OK: {out_mp4.name} ({out_mp4.stat().st_size/1_048_576:.1f} MB)", flush=True)
