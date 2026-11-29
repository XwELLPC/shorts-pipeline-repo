import subprocess
from pathlib import Path

FFMPEG = r"C:\Users\premc\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.0.2-full_build\bin\ffmpeg.exe"
scratch = Path(r"C:\Users\premc\.gemini\antigravity\brain\009f6489-8ee6-4695-973f-0deb4f4ec8a3\scratch")
shorts = Path(r"C:\Users\premc\Videos\Shorts")

clips_and_times = [
    ("v3_kai_day1_c1_7810s-7865s.mp4", [1, 10, 28, 42]),
    ("v3_kai_day1_c2_2930s-2985s.mp4", [2, 13, 32, 48]),
    ("v3_kai_day1_c3_11000s-11055s.mp4", [4, 23, 48]),
]

for clip, times in clips_and_times:
    for t in times:
        name = clip.replace(".mp4", "")
        out = scratch / f"review_{name}_{t}s.jpg"
        subprocess.run([
            FFMPEG, "-y", "-ss", str(t), "-i", str(shorts / clip),
            "-vframes", "1", "-update", "1", "-q:v", "2", str(out)
        ], capture_output=True)
        print(f"Extracted {out.name}")

print("All frames extracted!")
