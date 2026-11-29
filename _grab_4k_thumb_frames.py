import subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw

SCRATCH = Path(__file__).resolve().parent
OUT_DIR = SCRATCH / "thumb_4k_frames"
OUT_DIR.mkdir(exist_ok=True)
sys.path.insert(0, str(SCRATCH))
import viral_shorts_pipeline_v9 as v9

URL = "https://www.youtube.com/live/dSDUAAr-w_g"

# Get direct 4K video URL via yt-dlp -g once (fast ~2s)
res = subprocess.run(
    ["yt-dlp", "--cookies-from-browser", "chrome", "-f", "628/315/401/bv", "-g", URL],
    capture_output=True, text=True, check=True
)
stream_url = res.stdout.strip().splitlines()[0]
print("Got 4K stream URL cleanly.")

FRAMES = [
    ("mansion_penthouse_19274", 19274.0),
    ("mansion_garage_19290",    19290.5),
    ("station_bars_22596",      22596.0),
    ("station_gun_22613",       22613.5),
    ("cal_wide_25573",          25573.8),
    ("cal_close_25574",         25574.5),
    ("kai_full_26607",          26607.5),
    ("kai_full_26609",          26609.5),
    ("kai_full_26611",          26611.2),
    ("kai_full_26614",          26614.0),
    ("kai_full_26670",          26670.0),
    ("kai_full_26675",          26675.0),
]

for name, ts in FRAMES:
    out_p = OUT_DIR / f"{name}.png"
    if not out_p.exists():
        subprocess.run([
            v9.FFMPEG, "-y", "-ss", str(ts), "-i", stream_url,
            "-frames:v", "1", "-update", "1", str(out_p)
        ], capture_output=True, check=True)
        print("Saved:", out_p.name)
    else:
        print("Cached:", out_p.name)
