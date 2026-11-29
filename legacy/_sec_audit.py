import subprocess, sys
from pathlib import Path
import numpy as np

SCRATCH = Path(r"C:\Users\premc\.gemini\antigravity\brain\009f6489-8ee6-4695-973f-0deb4f4ec8a3\scratch")
PREVIEW_DIR = SCRATCH / "previews"
sys.path.insert(0, str(SCRATCH))
import viral_shorts_pipeline_v9 as v9


def sec_audit(name: str):
    p = PREVIEW_DIR / f"{name}.mp4"
    raw = subprocess.check_output([
        v9.FFMPEG, "-nostdin", "-i", str(p),
        "-f", "s16le", "-ac", "2", "-acodec", "pcm_s16le", "-ar", "16000", "-"
    ], stderr=subprocess.DEVNULL)
    pcm = np.frombuffer(raw, np.int16).astype(np.float32).reshape(-1, 2) / 32768.0
    mono, side = 0.5 * (pcm[:, 0] + pcm[:, 1]), 0.5 * (pcm[:, 0] - pcm[:, 1])
    sr = 16000
    print(f"\n=== 2s RESOLUTION AUDIT: {name} ===")
    for t in range(0, len(mono) // sr - 1, 2):
        seg_m = mono[t * sr:(t + 2) * sr]
        seg_s = side[t * sr:(t + 2) * sr]
        m_r = float(np.sqrt(np.mean(seg_m ** 2)))
        s_r = float(np.sqrt(np.mean(seg_s ** 2)))
        spec = np.abs(np.fft.rfft(seg_m * np.hanning(len(seg_m)))) + 1e-9
        freqs = np.fft.rfftfreq(len(seg_m), 1 / sr)
        mask = (freqs >= 110) & (freqs <= 1500)
        band = spec[mask]
        bf = freqs[mask]
        midi = np.round(69 + 12 * np.log2(bf / 440.0)).astype(int) % 12
        chroma = np.array([np.sum(band[midi == k] ** 2) for k in range(12)])
        cpk = float(np.max(chroma) / (np.sum(chroma) + 1e-9))
        print(f"  {t:2d}-{t+2:2d}s | m={m_r:.4f} s={s_r:.4f} chroma_pk={cpk:.2f}")


for nm in ["p_mega_mansion", "p_station_atk", "p_niko_joke", "p_cal_spawn", "p_5endings_spd"]:
    sec_audit(nm)
