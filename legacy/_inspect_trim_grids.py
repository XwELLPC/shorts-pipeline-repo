import subprocess, sys
from pathlib import Path
from faster_whisper import WhisperModel

SCRATCH = Path(r"C:\Users\premc\.gemini\antigravity\brain\009f6489-8ee6-4695-973f-0deb4f4ec8a3\scratch")
PREVIEW_DIR = SCRATCH / "previews"
sys.path.insert(0, str(SCRATCH))
import viral_shorts_pipeline_v9 as v9

# Extract detailed 2x3 grids ONLY for key windows of cal_spawn and 5endings_spd, plus mega_mansion
cmds = [
    ("p_cal_spawn.mp4", "select='gte(t,12)*lte(t,44)',fps=1/5,scale=480:270,tile=3x2", "_grid_cal_trim.jpg"),
    ("p_mega_mansion.mp4", "select='gte(t,4)*lte(t,55)',fps=1/8,scale=480:270,tile=3x2", "_grid_mansion_trim.jpg"),
    ("p_station_atk.mp4", "select='gte(t,1)*lte(t,53)',fps=1/8,scale=480:270,tile=3x2", "_grid_station_trim.jpg"),
    ("p_5endings_spd.mp4", "select='between(t,8,34)+between(t,63,89)',fps=1/7,scale=480:270,tile=3x2", "_grid_5endings_trim.jpg"),
]
for mp4, vf, out_name in cmds:
    subprocess.run([
        v9.FFMPEG, "-y", "-i", str(PREVIEW_DIR / mp4),
        "-vf", vf, "-frames:v", "1", "-q:v", "2", str(PREVIEW_DIR / out_name)
    ], check=True, capture_output=True)
    print("OK:", out_name)

# Precise Whisper word check on p_5endings_spd (pt1 & pt2)
model = WhisperModel("base", compute_type="int8")
pcm = v9.extract_pcm(PREVIEW_DIR / "p_5endings_spd.mp4", sr=16000)
segs, _ = model.transcribe(pcm, language="en", vad_filter=False)
print("\n=== TRANSCRIPT p_5endings_spd ===")
for s in segs:
    print(f"  [{s.start:5.1f}->{s.end:5.1f}] {s.text.strip()}")
