import subprocess, sys
from pathlib import Path
import numpy as np

SCRATCH = Path(r"C:\Users\premc\.gemini\antigravity\brain\009f6489-8ee6-4695-973f-0deb4f4ec8a3\scratch")
SHORTS = Path(r"C:\Users\premc\Videos\Shorts")
PREVIEW_DIR = SCRATCH / "previews"
sys.path.insert(0, str(SCRATCH))
import viral_shorts_pipeline_v9 as v9


def music_chroma_score(path: Path, t_start: float = None, t_end: float = None, label: str = None):
    cmd = [v9.FFMPEG, "-nostdin"]
    if t_start is not None:
        cmd += ["-ss", str(t_start)]
    cmd += ["-i", str(path)]
    if t_end is not None and t_start is not None:
        cmd += ["-t", str(t_end - t_start)]
    cmd += ["-f", "s16le", "-ac", "2", "-acodec", "pcm_s16le", "-ar", "16000", "-"]
    raw = subprocess.check_output(cmd, stderr=subprocess.DEVNULL)
    pcm = np.frombuffer(raw, np.int16).astype(np.float32).reshape(-1, 2) / 32768.0
    mono = 0.5 * (pcm[:, 0] + pcm[:, 1])
    side = 0.5 * (pcm[:, 0] - pcm[:, 1])

    win, hop = 8192, 4096
    frames = np.lib.stride_tricks.sliding_window_view(mono, win)[::hop]
    frms = np.sqrt(np.mean(frames ** 2, axis=1))
    sframes = np.lib.stride_tricks.sliding_window_view(side, win)[::hop]
    sfrms = np.sqrt(np.mean(sframes ** 2, axis=1))

    # Focus on musical melody/harmony range: 110 Hz - 1500 Hz
    spec = np.abs(np.fft.rfft(frames * np.hanning(win)[None, :], axis=1)) + 1e-9
    freqs = np.fft.rfftfreq(win, 1 / 16000)
    mask = (freqs >= 110) & (freqs <= 1500)
    band = spec[:, mask]
    b_freqs = freqs[mask]

    # Map bins to 12-semitone chroma
    midi = np.round(69 + 12 * np.log2(b_freqs / 440.0)).astype(int) % 12
    chroma = np.zeros((len(band), 12), dtype=np.float32)
    for k in range(12):
        chroma[:, k] = np.sum(band[:, midi == k] ** 2, axis=1)
    chroma_norm = chroma / (np.sum(chroma, axis=1, keepdims=True) + 1e-9)
    # Peakiness of pitch class (pure noise/sfx/dialogue transient ~= 1/12=0.083; sustained notes > 0.25)
    chroma_max = np.max(chroma_norm, axis=1)

    # Examine background / non-peak frames (15th..45th percentile of RMS)
    idx = np.argsort(frms)
    bg = idx[int(len(idx) * 0.15):int(len(idx) * 0.45)]
    bg_rms = float(np.median(frms[bg]))
    bg_side = float(np.median(sfrms[bg]))
    bg_chroma = float(np.median(chroma_max[bg]))
    # Sustained musical energy product: loud background * tonal chroma peak
    music_index = bg_rms * max(0.0, bg_chroma - 0.14) * 1000.0
    lbl = label or path.stem
    print(f"{lbl:30s} | bg_rms={bg_rms:.4f} | bg_side={bg_side:.4f} | chroma_pk={bg_chroma:.3f} | music_idx={music_index:5.2f}")


targets = [
    (SHORTS / "v5_kai_finale_c2_25054s-25110s.mp4", None, None, "OLD c2 (bridge OST)"),
    (SHORTS / "v5_kai_finale_c3_25372s-25428s.mp4", None, None, "OLD c3 (credits song!)"),
    (PREVIEW_DIR / "p_c1_eyeball.mp4", None, None, "p_c1_eyeball (full)"),
    (PREVIEW_DIR / "p_mega_mansion.mp4", None, None, "p_mega_mansion (full)"),
    (PREVIEW_DIR / "p_mega_mansion.mp4", 6.0, 56.0, "p_mega_mansion (6-56s)"),
    (PREVIEW_DIR / "p_station_atk.mp4", 0.0, 55.0, "p_station_atk (0-55s)"),
    (PREVIEW_DIR / "p_niko_joke.mp4", None, None, "p_niko_joke (full)"),
    (PREVIEW_DIR / "p_cal_spawn.mp4", 10.0, 44.0, "p_cal_spawn (10-44s no-cred)"),
    (PREVIEW_DIR / "p_5endings_spd.mp4", 5.0, 35.0, "p_5endings (5-35s pt1)"),
    (PREVIEW_DIR / "p_5endings_spd.mp4", 58.0, 96.0, "p_5endings (58-96s pt2)"),
]
for p, s, e, lbl in targets:
    if p.exists():
        music_chroma_score(p, s, e, lbl)
