"""
Download 3 4K 60fps slices from Kai Cenat's BEATING GTA 6 *FINALE* stream
and extract complete Whisper (VAD=False & VAD=True) word timings + VTT reference
so subtitles have zero dropped lines before rendering.
"""
import json
import sys
from pathlib import Path
from faster_whisper import WhisperModel

SCRATCH = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRATCH))
import viral_shorts_pipeline_v9 as v9

URL = "https://www.youtube.com/live/dSDUAAr-w_g"
WORK_DIR = Path.home() / "Videos" / "Shorts" / "work_v5_kai_finale"
WORK_DIR.mkdir(parents=True, exist_ok=True)

CLIPS = [
    {"id": "c1", "start": 24052, "end": 24107, "tag": "v5_kai_finale_c1",
     "desc": "Eyeball Fell Off — Helicopter Skyscraper Fight"},
    {"id": "c2", "start": 25054, "end": 25110, "tag": "v5_kai_finale_c2",
     "desc": "Everyone Dies — GTA 6 Finale Ocean Bridge Climax"},
    {"id": "c3", "start": 25372, "end": 25428, "tag": "v5_kai_finale_c3",
     "desc": "Worst Ending Crashout — Forced To Free Roam As Cal"},
]


def main():
    vtt_events = v9.parse_vtt_events(SCRATCH / "kai_finale.en.vtt")
    print("Loading Whisper medium (int8)...", flush=True)
    model = WhisperModel("medium", compute_type="int8")
    prompt = "Kai Cenat, GTA 6, Vice City, Jason, Lucia, Cal, Giorgio, plot armor, eyeball, death wish, ABC, free roam, worst ending"

    summary = {}
    for clip in CLIPS:
        tag, st, et = clip["tag"], clip["start"], clip["end"]
        raw_mp4 = WORK_DIR / f"raw_{tag}.mp4"
        if not raw_mp4.exists() or raw_mp4.stat().st_size < 1_000_000:
            print(f"\n[Download 4K 60fps] {tag} ({st}s-{et}s)...", flush=True)
            v9.run_cmd([
                "yt-dlp",
                "--cookies-from-browser", "chrome",
                "--download-sections", f"*{st}-{et}",
                "-f", "628+251/315+251/628+140/315+140/401+251/623+251/308+251/bv*+ba",
                "--merge-output-format", "mp4",
                "-o", str(raw_mp4),
                URL,
            ])

        mb = raw_mp4.stat().st_size / 1_048_576
        print(f"  Raw 4K file ready: {raw_mp4.name} ({mb:.1f} MB)", flush=True)

        # Decode audio & run Whisper both WITHOUT VAD (captures everything) and WITH VAD
        pcm = v9.extract_pcm(raw_mp4, sr=16000)

        segs_novad, _ = model.transcribe(
            pcm, language="en", word_timestamps=True,
            initial_prompt=prompt, beam_size=5, temperature=0.0,
            condition_on_previous_text=False, repetition_penalty=1.15,
            vad_filter=False,
        )
        words_novad = []
        for s in segs_novad:
            if s.words:
                for w in s.words:
                    words_novad.append([round(float(w.start), 3), round(float(w.end), 3), w.word.strip()])

        words_vad = [
            [round(ws, 3), round(we, 3), wt]
            for ws, we, wt in v9.transcribe_pro(pcm, model, prompt, safe_mode=False)
        ]

        vtt_ref = [
            [round(max(0.0, ts - st), 2), round(te - st, 2), txt]
            for ts, te, txt in vtt_events
            if te >= st - 1 and ts <= et + 1
        ]

        summary[tag] = {
            "clip": clip,
            "raw_mb": round(mb, 2),
            "words_novad": words_novad,
            "words_vad": words_vad,
            "vtt_ref": vtt_ref,
        }
        print(f"  [{tag}] novad={len(words_novad)} words | vad={len(words_vad)} words | vtt={len(vtt_ref)} cues", flush=True)

    out_json = WORK_DIR / "transcripts_audit.json"
    out_json.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"\nSaved full transcript audit to {out_json}", flush=True)


if __name__ == "__main__":
    main()
