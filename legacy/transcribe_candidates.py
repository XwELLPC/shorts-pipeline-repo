import sys
from pathlib import Path
from faster_whisper import WhisperModel

SCRATCH = Path(r"C:\Users\premc\.gemini\antigravity\brain\009f6489-8ee6-4695-973f-0deb4f4ec8a3\scratch")
sys.path.insert(0, str(SCRATCH))
import viral_shorts_pipeline_v9 as v9

model = WhisperModel("medium", compute_type="int8")
prompt = "Kai Cenat, GTA 6, Vice City, Jason, Lucia, Cal, Speed, IShowSpeed, endings, cops, screaming, chat"

for m4a in sorted(SCRATCH.glob("cand*.m4a")):
    print(f"\n=== {m4a.name} ===")
    pcm = v9.extract_pcm(m4a, sr=16000)
    rms = v9.compute_audio_energy_curve(pcm, sr=16000, hop_sec=1.0)
    words = v9.transcribe_pro(pcm, model, prompt, safe_mode=False)
    # group by ~8s buckets to inspect pacing & dialogue cleanly
    buckets = {}
    for ws, we, wt in words:
        b = int(ws // 8) * 8
        buckets.setdefault(b, []).append(wt)
    for b in sorted(buckets):
        e = float(rms[min(len(rms)-1, b // 1)]) if len(rms) else 0.0
        print(f"  [{b:2d}s-{b+8:2d}s rms={rms[b:b+8].max() if len(rms)>b else 0:.2f}] {' '.join(buckets[b])}")
