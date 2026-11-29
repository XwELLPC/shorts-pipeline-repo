import bisect
import re
import subprocess
import sys
from pathlib import Path
import numpy as np

SCRATCH = Path(r"C:\Users\premc\.gemini\antigravity\brain\009f6489-8ee6-4695-973f-0deb4f4ec8a3\scratch")
SHORTS = Path(r"C:\Users\premc\Videos\Shorts")
sys.path.insert(0, str(SCRATCH))
import viral_shorts_pipeline_v9 as v9


def inspect_timeline(path: Path, hop_sec: float = 2.0):
    cmd = [v9.FFMPEG, "-nostdin", "-i", str(path), "-f", "s16le", "-ac", "2", "-acodec", "pcm_s16le", "-ar", "16000", "-"]
    raw = subprocess.check_output(cmd, stderr=subprocess.DEVNULL)
    pcm = np.frombuffer(raw, np.int16).astype(np.float32).reshape(-1, 2) / 32768.0
    mono = 0.5 * (pcm[:, 0] + pcm[:, 1])
    side = 0.5 * (pcm[:, 0] - pcm[:, 1])
    sr = 16000
    step = int(sr * hop_sec)
    n = len(mono) // step
    print(f"\n--- Timeline: {path.name} ({len(mono)/sr:.1f}s) ---")
    for i in range(n):
        seg_m = mono[i * step:(i + 1) * step]
        seg_s = side[i * step:(i + 1) * step]
        m_rms = float(np.sqrt(np.mean(seg_m ** 2)))
        s_rms = float(np.sqrt(np.mean(seg_s ** 2)))
        print(f"  {i*hop_sec:4.0f}-{(i+1)*hop_sec:4.0f}s | mono={m_rms:.4f} side={s_rms:.4f} | {'#' * min(20, int(m_rms*80))}")


def main():
    for name in [
        "cand5_5endings.m4a",
        "cand7_cal_freeroam.m4a",
        "cand8_mansion.m4a",
        "cand1_killme.m4a",
    ]:
        inspect_timeline(SCRATCH / name, hop_sec=4.0)

    for mp4 in [
        "v5_kai_finale_c1_24052s-24107s.mp4",
        "v5_kai_finale_c2_25054s-25110s.mp4",
        "v5_kai_finale_c3_25372s-25428s.mp4",
    ]:
        inspect_timeline(SHORTS / mp4, hop_sec=4.0)

    # Search VTT for top hype/funny moments with ZERO [music] cues nearby (+/-10s)
    events = v9.parse_vtt_events(SCRATCH / "kai_finale.en.vtt")
    starts = [e[0] for e in events]
    funny_re = re.compile(
        r"\b(eyeball|cal|speed|worst ending|five endings|5 endings|mansion|locked up|plot armor|"
        r"wtf|what the f|oh my god|no way|crazy|screaming|dead|died|killed|cops|arrested|police|"
        r"busted|wasted|chills|pause|ay yo|ayo|clip that)\b",
        re.I,
    )
    hits = []
    for t in range(120, int(events[-1][1]) - 60, 4):
        il = bisect.bisect_left(starts, t)
        ir = bisect.bisect_right(starts, t + 52)
        if ir - il < 8:
            continue
        il_pad = bisect.bisect_left(starts, t - 5)
        ir_pad = bisect.bisect_right(starts, t + 57)
        pad_txt = " ".join(e[2] for e in events[il_pad:ir_pad])
        if "[music]" in pad_txt.lower():
            continue
        win_txt = " ".join(e[2] for e in events[il:ir])
        f_cnt = len(funny_re.findall(win_txt))
        h_cnt = len(v9.HYPE_REGEX.findall(win_txt))
        scr_cnt = len(re.findall(r"\[screaming\]|\[laughter\]", win_txt, re.I))
        wps = len(win_txt.split()) / 52.0
        sc = f_cnt * 12 + h_cnt * 10 + scr_cnt * 20 + wps * 5
        hits.append((sc, t, t + 52, scr_cnt, win_txt[:220]))

    hits.sort(reverse=True)
    print("\n=== TOP 18 STRICTLY ZERO-[music] VIRAL CANDIDATES IN STREAM ===")
    chosen = []
    for sc, s, e, scr, txt in hits:
        if any(abs(s - cs) < 120 for cs in chosen):
            continue
        chosen.append(s)
        print(f"{len(chosen):2d}. sc={sc:5.1f} scream={scr} | {s:5d}s-{e:5d}s | {txt}")
        if len(chosen) >= 18:
            break


if __name__ == "__main__":
    main()
