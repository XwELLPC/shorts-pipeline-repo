import subprocess, sys
from pathlib import Path

SCRATCH = Path(r"C:\Users\premc\.gemini\antigravity\brain\009f6489-8ee6-4695-973f-0deb4f4ec8a3\scratch")
PREVIEW_DIR = SCRATCH / "previews"
PREVIEW_DIR.mkdir(exist_ok=True)
URL = "https://www.youtube.com/live/dSDUAAr-w_g"

# Zero-music / low-risk viral candidates to inspect visually + auditorily
TARGETS = [
    ("p_c1_eyeball",    24052, 24112),  # Eyeball fell off (need to verify no OST music)
    ("p_raul_burned",   10180, 10238),  # "Oh they burned him! Raul not gonna make it"
    ("p_killme_loop",   12292, 12348),  # "They're gonna kill me!" funny NPC/chair glitch or firefight?
    ("p_mega_mansion",  19242, 19298),  # "WE HAVE A MEGA MANSION CHAT!"
    ("p_niko_joke",     21820, 21872),  # "Niko should have killed him [laughter]"
    ("p_station_atk",   22588, 22646),  # "They're attacking the station!"
    ("p_cal_spawn",     25535, 25595),  # "Who do I play?! CAL?! Get out of my way!"
    ("p_5endings_spd",  26594, 26692),  # "THERE'S FIVE ENDINGS?! Speed got the worst ending?!"
]

for name, s, e in TARGETS:
    out_mp4 = PREVIEW_DIR / f"{name}.mp4"
    if out_mp4.exists() and out_mp4.stat().st_size > 200_000:
        print(f"SKIP existing: {name}")
        continue
    print(f"Downloading preview {name} ({s}s-{e}s)...", flush=True)
    subprocess.run([
        "yt-dlp", "--cookies-from-browser", "chrome",
        "--download-sections", f"*{s}-{e}",
        "-f", "18/22/bv[height<=720]+ba/b",
        "--merge-output-format", "mp4",
        "-o", str(out_mp4),
        URL,
    ], check=False)
