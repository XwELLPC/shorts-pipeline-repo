import json
import sys
from pathlib import Path
from faster_whisper import WhisperModel

SCRATCH = Path(r"C:\Users\premc\.gemini\antigravity\brain\009f6489-8ee6-4695-973f-0deb4f4ec8a3\scratch")
WORK_DIR = Path(r"C:\Users\premc\Videos\Shorts\work_v5_safe")
sys.path.insert(0, str(SCRATCH))
import viral_shorts_pipeline_v9 as v9


def main():
    vtt_events = v9.parse_vtt_events(SCRATCH / "kai_finale.en.vtt")
    print("Loading Whisper medium (int8)...", flush=True)
    model = WhisperModel("medium", compute_type="int8")
    prompt = (
        "Kai Cenat, GTA 6, Vice City, Jason, Lucia, Cal, Giorgio, Speed, IShowSpeed, "
        "penthouse, mega mansion, sky garage, precinct, station, five endings, worst ending, story complete"
    )

    items = [
        ("raw_mansion_19252_19303", 19252),
        ("raw_station_22591_22645", 22591),
        ("raw_cal_25548_25581",     25548),
        ("raw_5end_pt1_26597_26622",26597),
        ("raw_5end_pt2_26657_26690",26657),
    ]

    audit = {}
    for stem, st in items:
        mp4 = WORK_DIR / f"{stem}.mp4"
        if not mp4.exists():
            print("MISSING:", mp4)
            continue
        safety = v9.audit_copyright_safety(mp4, vtt_events=vtt_events, vtt_offset_sec=float(st))
        pcm = v9.extract_pcm(mp4, sr=16000)
        rms_curve = v9.compute_audio_energy_curve(pcm, sr=16000, hop_sec=0.5)

        segs_novad, _ = model.transcribe(
            pcm, language="en", word_timestamps=True,
            initial_prompt=prompt, beam_size=5, temperature=0.0,
            condition_on_previous_text=False, repetition_penalty=1.15,
            vad_filter=False,
        )
        words_novad = [
            [round(float(w.start), 3), round(float(w.end), 3), w.word.strip()]
            for s in segs_novad if s.words for w in s.words
        ]
        words_vad = [
            [round(ws, 3), round(we, 3), wt]
            for ws, we, wt in v9.transcribe_pro(pcm, model, prompt, safe_mode=False)
        ]

        # Extract top 3 audio energy spikes (for automatic reaction punch-zooms!)
        peaks = []
        for idx in sorted(range(len(rms_curve)), key=lambda i: rms_curve[i], reverse=True):
            t_sec = idx * 0.5
            if t_sec < 2.0:
                continue
            if all(abs(t_sec - p) >= 6.0 for p in peaks):
                peaks.append(round(t_sec, 1))
            if len(peaks) >= 4:
                break

        audit[stem] = {
            "start_abs": st,
            "safety": safety,
            "peaks": sorted(peaks),
            "words_novad": words_novad,
            "words_vad": words_vad,
        }
        print(f"[{stem}] safe={safety['safe']} ({safety['risk']} idx={safety['music_idx']} cues={safety['vtt_music_cues']}) | novad={len(words_novad)} vad={len(words_vad)} | peaks={sorted(peaks)}", flush=True)

    out_json = WORK_DIR / "audit_safe_v5.json"
    out_json.write_text(json.dumps(audit, indent=2), encoding="utf-8")
    print("Saved:", out_json)


if __name__ == "__main__":
    main()
