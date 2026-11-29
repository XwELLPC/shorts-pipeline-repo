import bisect
import subprocess
import sys
from pathlib import Path
import numpy as np

SCRATCH = Path(r"C:\Users\premc\.gemini\antigravity\brain\009f6489-8ee6-4695-973f-0deb4f4ec8a3\scratch")
SHORTS = Path(r"C:\Users\premc\Videos\Shorts")
sys.path.insert(0, str(SCRATCH))
import viral_shorts_pipeline_v9 as v9


def inspect_vtt_range(events, starts, name, s, e):
    print(f"\n=== VTT [{name}] {s}s -> {e}s ===")
    il = bisect.bisect_left(starts, s - 2)
    ir = bisect.bisect_right(starts, e + 2)
    for ts, te, txt in events[il:ir]:
        print(f"  [{ts:7.1f}s] {txt}")


def check_spectrum_peaks(path: Path, t_start: float, t_end: float, label: str):
    cmd = [
        v9.FFMPEG, "-nostdin", "-ss", str(t_start), "-i", str(path),
        "-t", str(t_end - t_start), "-f", "s16le", "-ac", "2", "-acodec", "pcm_s16le", "-ar", "16000", "-"
    ]
    raw = subprocess.check_output(cmd, stderr=subprocess.DEVNULL)
    pcm = np.frombuffer(raw, np.int16).astype(np.float32).reshape(-1, 2) / 32768.0
    mono = 0.5 * (pcm[:, 0] + pcm[:, 1])
    side = 0.5 * (pcm[:, 0] - pcm[:, 1])
    spec = np.abs(np.fft.rfft(mono * np.hanning(len(mono))))
    freqs = np.fft.rfftfreq(len(mono), 1 / 16000)
    top_idx = np.argsort(spec)[::-1][:6]
    top_hz = [(round(float(freqs[i]), 1), round(float(spec[i]), 1)) for i in top_idx]
    print(f"  [{label} {t_start}-{t_end}s] mono_rms={np.sqrt(np.mean(mono**2)):.4f} side_rms={np.sqrt(np.mean(side**2)):.4f} top_hz={top_hz[:4]}")


def main():
    events = v9.parse_vtt_events(SCRATCH / "kai_finale.en.vtt")
    starts = [e[0] for e in events]

    for name, s, e in [
        ("C1 Eyeball", 24050, 24115),
        ("C3 Post-Credits Cal Spawn", 25412, 25600),
        ("5 Endings + Speed", 26585, 26710),
        ("Whing PC/PlayStation", 26245, 26315),
        ("Aura / Music check", 14900, 14965),
        ("Mega Mansion", 19240, 19315),
        ("Niko Bellic Joke", 21815, 21875),
        ("Station Under Attack", 22585, 22650),
        ("Raul Burned", 10180, 10245),
        ("KillMe Loop", 12288, 12350),
    ]:
        inspect_vtt_range(events, starts, name, s, e)

    print("\n=== SPECTRAL PITCH CHECK IN SPEECH GAPS ===")
    c1 = SHORTS / "v5_kai_finale_c1_24052s-24107s.mp4"
    c2 = SHORTS / "v5_kai_finale_c2_25054s-25110s.mp4"
    c3 = SHORTS / "v5_kai_finale_c3_25372s-25428s.mp4"
    if c1.exists():
        check_spectrum_peaks(c1, 7.0, 10.0, "c1 gap 7-10s")
        check_spectrum_peaks(c1, 25.0, 39.0, "c1 quiet 25-39s")
    if c2.exists():
        check_spectrum_peaks(c2, 11.5, 16.5, "c2 music 11-16s")
        check_spectrum_peaks(c2, 35.0, 46.0, "c2 crying 35-46s")
    if c3.exists():
        check_spectrum_peaks(c3, 19.5, 24.0, "c3 credits gap 19-24s")
        check_spectrum_peaks(c3, 43.5, 46.0, "c3 gap 43-46s")


if __name__ == "__main__":
    main()
