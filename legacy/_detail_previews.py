import subprocess, sys
from pathlib import Path
import numpy as np
from faster_whisper import WhisperModel

SCRATCH = Path(r"C:\Users\premc\.gemini\antigravity\brain\009f6489-8ee6-4695-973f-0deb4f4ec8a3\scratch")
PREVIEW_DIR = SCRATCH / "previews"
sys.path.insert(0, str(SCRATCH))
import viral_shorts_pipeline_v9 as v9


def check_windows(name: str, win_sec: float = 5.0):
    p = PREVIEW_DIR / f"{name}.mp4"
    raw = subprocess.check_output([
        v9.FFMPEG, "-nostdin", "-i", str(p),
        "-f", "s16le", "-ac", "2", "-acodec", "pcm_s16le", "-ar", "16000", "-"
    ], stderr=subprocess.DEVNULL)
    pcm = np.frombuffer(raw, np.int16).astype(np.float32).reshape(-1, 2) / 32768.0
    mono, side = 0.5 * (pcm[:, 0] + pcm[:, 1]), 0.5 * (pcm[:, 0] - pcm[:, 1])
    sr = 16000
    step = int(sr * win_sec)
    print(f"\n=== Audio windows: {name} ===")
    for i in range(len(mono) // step):
        m = mono[i * step:(i + 1) * step]
        s = side[i * step:(i + 1) * step]
        m_rms = float(np.sqrt(np.mean(m ** 2)))
        s_rms = float(np.sqrt(np.mean(s ** 2)))
        # Compute spectral flatness in 80-800 Hz
        w_n = 4096
        frames = np.lib.stride_tricks.sliding_window_view(m, w_n)[::2048]
        spec = np.abs(np.fft.rfft(frames * np.hanning(w_n)[None, :], axis=1)) + 1e-9
        low = spec[:, 20:205]
        tonal = float(np.median(1.0 - np.exp(np.mean(np.log(low), axis=1)) / (np.mean(low, axis=1) + 1e-9)))
        print(f"  {i*win_sec:4.0f}-{(i+1)*win_sec:4.0f}s | m={m_rms:.4f} s={s_rms:.4f} tonal={tonal:.3f}")


for nm in ["p_c1_eyeball", "p_cal_spawn", "p_mega_mansion", "p_station_atk", "p_5endings_spd"]:
    check_windows(nm, 5.0)

model = WhisperModel("base", compute_type="int8")
for nm in ["p_cal_spawn", "p_mega_mansion", "p_station_atk", "p_niko_joke"]:
    pcm = v9.extract_pcm(PREVIEW_DIR / f"{nm}.mp4", sr=16000)
    segs, _ = model.transcribe(pcm, language="en", vad_filter=False)
    print(f"\n=== TRANSCRIPT {nm} ===")
    for sg in segs:
        print(f"  [{sg.start:5.1f}->{sg.end:5.1f}] {sg.text.strip()}")
