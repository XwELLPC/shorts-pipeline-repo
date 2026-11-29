import subprocess, sys
from pathlib import Path
from faster_whisper import WhisperModel

SCRATCH = Path(r"C:\Users\premc\.gemini\antigravity\brain\009f6489-8ee6-4695-973f-0deb4f4ec8a3\scratch")
sys.path.insert(0, str(SCRATCH))
import viral_shorts_pipeline_v9 as v9

FFMPEG = v9.FFMPEG
URL = "https://www.youtube.com/live/dSDUAAr-w_g"

# 1. Grab two extra m4a samples
for name, s, e in [("cand6_lockedup", 11673, 11728), ("cand7_cal_freeroam", 25538, 25595)]:
    out = SCRATCH / f"{name}.m4a"
    if not out.exists():
        subprocess.run([
            "yt-dlp", "--cookies-from-browser", "chrome",
            "--download-sections", f"*{s}-{e}", "-f", "140/251",
            "-o", str(SCRATCH / f"{name}.%(ext)s"), URL
        ], check=False)

# 2. Get direct video stream URL (format 628/315 or 400/308) and grab quick keyframes
res = subprocess.run([
    "yt-dlp", "--cookies-from-browser", "chrome", "-f", "312/299/628", "-g", URL
], capture_output=True, text=True)
vid_url = res.stdout.strip().splitlines()[0] if res.returncode == 0 and res.stdout.strip() else None
print("Stream URL obtained:", bool(vid_url))
if vid_url:
    for t in [11688, 12305, 24098, 25080, 25105, 25395, 25550, 26615]:
        out_jpg = SCRATCH / f"peek_{t}.jpg"
        if not out_jpg.exists():
            subprocess.run([
                FFMPEG, "-y", "-ss", str(t), "-i", vid_url,
                "-vframes", "1", "-vf", "scale=1280:-1", "-q:v", "4", str(out_jpg)
            ], capture_output=True)

# 3. Unfiltered Whisper (vad_filter=False) on cand2, cand3, cand4, cand5, cand6, cand7
model = WhisperModel("medium", compute_type="int8")
prompt = "Kai Cenat, GTA 6, Vice City, Jason, Lucia, Cal, Speed, IShowSpeed, endings, cops, screaming"
for m4a in sorted(SCRATCH.glob("cand*.m4a")):
    print(f"\n=== UNFILTERED {m4a.name} ===")
    pcm = v9.extract_pcm(m4a, sr=16000)
    segs, _ = model.transcribe(
        pcm, language="en", word_timestamps=False, initial_prompt=prompt,
        beam_size=3, temperature=0.0, condition_on_previous_text=False, vad_filter=False
    )
    for seg in segs:
        print(f"  [{seg.start:5.1f}s - {seg.end:5.1f}s] {seg.text.strip()}")
