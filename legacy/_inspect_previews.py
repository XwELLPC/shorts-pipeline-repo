import subprocess, sys
from pathlib import Path
import cv2, numpy as np

SCRATCH = Path(r"C:\Users\premc\.gemini\antigravity\brain\009f6489-8ee6-4695-973f-0deb4f4ec8a3\scratch")
PREVIEW_DIR = SCRATCH / "previews"
sys.path.insert(0, str(SCRATCH))
import viral_shorts_pipeline_v9 as v9

for mp4 in sorted(PREVIEW_DIR.glob("p_*.mp4")):
    if mp4.name.endswith(".part"):
        continue
    sheet = PREVIEW_DIR / f"_sheet_{mp4.stem}.jpg"
    if not sheet.exists():
        # Extract 6 evenly spaced frames as 3x2 contact sheet (each 480x270)
        subprocess.run([
            v9.FFMPEG, "-y", "-i", str(mp4),
            "-vf", "fps=1/9,scale=480:270,tile=3x2",
            "-frames:v", "1", "-q:v", "2", str(sheet)
        ], capture_output=True)
    # Also measure gap music score & loudness
    raw = subprocess.check_output([
        v9.FFMPEG, "-nostdin", "-i", str(mp4),
        "-f", "s16le", "-ac", "2", "-acodec", "pcm_s16le", "-ar", "16000", "-"
    ], stderr=subprocess.DEVNULL)
    pcm = np.frombuffer(raw, np.int16).astype(np.float32).reshape(-1, 2) / 32768.0
    mono, side = 0.5 * (pcm[:, 0] + pcm[:, 1]), 0.5 * (pcm[:, 0] - pcm[:, 1])
    win, hop = 4096, 2048
    if len(mono) < win:
        continue
    frames = np.lib.stride_tricks.sliding_window_view(mono, win)[::hop]
    sframes = np.lib.stride_tricks.sliding_window_view(side, win)[::hop]
    frms = np.sqrt(np.mean(frames**2, axis=1))
    sfrms = np.sqrt(np.mean(sframes**2, axis=1))
    spec = np.abs(np.fft.rfft(frames * np.hanning(win)[None, :], axis=1)) + 1e-9
    low = spec[:, 15:256]
    tonal = 1.0 - (np.exp(np.mean(np.log(low), axis=1)) / (np.mean(low, axis=1) + 1e-9))
    idx = np.argsort(frms)
    bg = idx[int(len(idx)*0.10):int(len(idx)*0.40)]
    print(f"{mp4.stem:20s} | bg_rms={np.median(frms[bg]):.4f} bg_side={np.median(sfrms[bg]):.4f} tonal={np.median(tonal[bg]):.3f} sheet={sheet.exists()}")
