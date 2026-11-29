import cv2, subprocess, sys
from pathlib import Path

SCRATCH = Path(r"C:\Users\premc\.gemini\antigravity\brain\009f6489-8ee6-4695-973f-0deb4f4ec8a3\scratch")
im = cv2.imread(str(SCRATCH / "layout_3600.png"))
print("x=20 y=860..868:", [(y, im[y, 20].tolist()) for y in range(860, 868)])
print("x=20 y=1286..1302:", [(y, im[y, 20].tolist()) for y in range(1286, 1302)])
print("y=900 x=775..788:", [(x, im[900, x].tolist()) for x in range(775, 788)])

URL = "https://www.youtube.com/live/dSDUAAr-w_g"
SAMPLES = [
    ("cand1_killme", 12293, 12350),
    ("cand2_eyeball", 24047, 24105),
    ("cand3_finale_die", 25052, 25110),
    ("cand4_worst_cal", 25355, 25425),
    ("cand5_5endings", 26595, 26692),
]

for name, s, e in SAMPLES:
    out_aud = SCRATCH / f"{name}.m4a"
    if not out_aud.exists():
        print(f"Downloading audio sample {name} ({s}-{e})...")
        subprocess.run([
            "yt-dlp", "--cookies-from-browser", "chrome",
            "--download-sections", f"*{s}-{e}",
            "-f", "140/251",
            "-o", str(SCRATCH / f"{name}.%(ext)s"),
            URL
        ], check=False)
