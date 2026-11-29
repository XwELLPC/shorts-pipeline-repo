import bisect
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
from faster_whisper import WhisperModel

SCRATCH = Path(r"C:\Users\premc\.gemini\antigravity\brain\009f6489-8ee6-4695-973f-0deb4f4ec8a3\scratch")
SHORTS = Path(r"C:\Users\premc\Videos\Shorts")
sys.path.insert(0, str(SCRATCH))
import viral_shorts_pipeline_v9 as v9


def check_music_risk(path: Path) -> None:
    cmd = [v9.FFMPEG, "-nostdin", "-i", str(path), "-f", "s16le", "-ac", "2", "-acodec", "pcm_s16le", "-ar", "16000", "-"]
    raw = subprocess.check_output(cmd, stderr=subprocess.DEVNULL)
    pcm = np.frombuffer(raw, np.int16).astype(np.float32).reshape(-1, 2) / 32768.0
    mono = 0.5 * (pcm[:, 0] + pcm[:, 1])
    side = 0.5 * (pcm[:, 0] - pcm[:, 1])

    win, hop = 4096, 2048
    frames = np.lib.stride_tricks.sliding_window_view(mono, win)[::hop]
    sframes = np.lib.stride_tricks.sliding_window_view(side, win)[::hop]
    window = np.hanning(win)[None, :]
    spec = np.abs(np.fft.rfft(frames * window, axis=1)) + 1e-9

    frame_rms = np.sqrt(np.mean(frames ** 2, axis=1))
    sframe_rms = np.sqrt(np.mean(sframes ** 2, axis=1))

    low_band = spec[:, 15:256]
    geo = np.exp(np.mean(np.log(low_band), axis=1))
    ari = np.mean(low_band, axis=1)
    tonality = 1.0 - (geo / (ari + 1e-9))

    q_idx = np.argsort(frame_rms)
    bg_idx = q_idx[int(len(q_idx) * 0.10):int(len(q_idx) * 0.40)]
    bg_rms = float(np.median(frame_rms[bg_idx]))
    bg_side = float(np.median(sframe_rms[bg_idx]))
    bg_tonal = float(np.median(tonality[bg_idx]))

    if bg_tonal > 0.72 and bg_rms > 0.012:
        risk = "HIGH"
    elif bg_rms > 0.010 or bg_side > 0.008:
        risk = "MED"
    else:
        risk = "LOW"

    print(f"{path.name:40s} | bg_rms={bg_rms:.4f} | bg_side={bg_side:.4f} | bg_tonal={bg_tonal:.3f} | risk={risk}")


def main() -> None:
    print("=== HARMONIC BACKGROUND MUSIC ANALYSIS ===")
    for name in [
        "v5_kai_finale_c1_24052s-24107s.mp4",
        "v5_kai_finale_c2_25054s-25110s.mp4",
        "v5_kai_finale_c3_25372s-25428s.mp4",
    ]:
        p = SHORTS / name
        if p.exists():
            check_music_risk(p)

    for p in sorted(SCRATCH.glob("cand*.m4a")):
        check_music_risk(p)

    print("\n=== WHISPER BASE TRANSCRIPTS OF MUSIC-SAFE CANDIDATES ===")
    model = WhisperModel("base", compute_type="int8")
    for name in [
        "cand1_killme.m4a",
        "cand5_5endings.m4a",
        "cand6_lockedup.m4a",
        "cand7_cal_freeroam.m4a",
        "cand8_mansion.m4a",
        "cand9_aura.m4a",
    ]:
        p = SCRATCH / name
        if not p.exists():
            continue
        pcm = v9.extract_pcm(p, sr=16000)
        segs, _ = model.transcribe(pcm, language="en", vad_filter=True)
        txt = " ".join(s.text.strip() for s in segs)
        print(f"\n[{name}]\n  {txt[:600]}")


if __name__ == "__main__":
    main()
