"""
Kai Cenat GTA 6 Finale — Clips 14 & 15 Targeted V11 Quality Upgrade (Clip 13 untouched)
====================================================================================
Addresses every single critique cleanly:
  1. Facecam NEVER disappears: dramatic gameplay sections use `gameplay_pip` (460x260 crisp
     <=1.0x native corner overlay) so Kai stays live on-screen 100% of the time.
  2. Crisp, non-blurry facecam: Split Mode capped at 580px with wide `720x386` crop (<=1.50x scale)
     + AMD FidelityFX CAS Adaptive Sharpening (`cas=0.45`) and pure Lanczos scaling.
  3. Natural context pacing & zero white smear glitches: smooth story continuity, 0 white flash
     smears, 0 lingering title banner above Kai's head in fullcam, 0 black credits screen.
  4. Keeps V10 viral italic neon subtitles (`Arial Black`, semantic neon keywords, adaptive Y).
"""

import sys
from pathlib import Path

SCRATCH = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRATCH))
import viral_shorts_pipeline_v9 as v9

OUT_DIR = Path.home() / "Videos" / "Shorts"
WORK = OUT_DIR / "work_v11"
SEG_DIR = WORK / "v11_segs"
SEG_DIR.mkdir(parents=True, exist_ok=True)

STATION_MP4 = WORK / "raw_station_22590_22645.mp4"
CAL_MP4     = WORK / "raw_cal_25544_25582.mp4"
PT1_MP4     = WORK / "raw_5end_pt1_26596_26623.mp4"
PT2_MP4     = WORK / "raw_5end_pt2_26656_26690.mp4"

WORDS_C2 = [
    (0.00, 0.48, "OH,"), (0.48, 1.70, "WHAT"), (1.70, 1.84, "THE"), (1.84, 2.30, "FUCK?!"),
    (4.86, 5.06, "WHAT'S"), (5.06, 5.28, "HAPPENING"), (5.28, 5.48, "OUT"), (5.48, 5.68, "THERE?!"),
    (5.68, 5.94, "THEY'RE"), (5.94, 6.12, "ATTACKING"), (6.12, 6.42, "THE"), (6.42, 6.85, "STATION!"),
    (7.68, 7.90, "WHAT"), (7.90, 8.24, "FUCK"), (8.24, 8.42, "IS"), (8.42, 8.62, "GOING"), (8.62, 9.05, "ON?!"),
    (9.22, 9.68, "THEY'RE"), (9.68, 9.88, "HERE!"), (9.88, 10.20, "I"), (10.20, 10.38, "TOLD"),
    (10.38, 10.70, "YOU,"), (10.70, 11.08, "LET"), (11.08, 11.20, "ME"), (11.20, 11.55, "OUT!"),
    (11.84, 12.16, "YOU"), (12.16, 13.00, "CRAZY,"), (13.00, 13.12, "TELL"), (13.12, 13.30, "ME"),
    (13.30, 13.40, "HOW"), (13.40, 13.52, "YOU"), (13.52, 13.80, "KNEW!"),
    (18.00, 18.40, "OH"), (18.40, 18.80, "MY"), (18.80, 18.94, "GOD,"),
    (18.94, 19.10, "HE"), (19.10, 19.28, "GOT"), (19.28, 19.48, "BEEF"),
    (19.48, 19.68, "WITH"), (19.68, 20.16, "EVERYBODY,"), (20.16, 20.60, "CHAT!!"),
    (30.00, 30.32, "OPEN"), (30.32, 30.50, "IT"), (30.50, 31.12, "UP!"),
    (31.12, 31.80, "COME ON,"), (32.04, 32.28, "WE'RE"), (32.28, 32.48, "GETTING"),
    (32.48, 32.68, "OUT"), (32.68, 33.16, "RECEPTION!"),
    (35.38, 35.54, "WHO"), (35.54, 35.90, "THE"), (35.90, 36.28, "FUCK"), (36.28, 36.60, "ARE"), (36.60, 36.85, "YOU?!"),
    (37.20, 37.90, "OTHER"), (37.90, 38.30, "WAY!"), (38.74, 39.10, "GO!"),
    (40.32, 40.72, "SHIT,"), (40.72, 41.42, "SHIT!"), (41.78, 42.35, "MOVE!"),
    (46.94, 47.66, "LET"), (47.66, 47.98, "ME"), (47.98, 49.00, "PLEASE..."),
    (49.00, 50.14, "DO"), (50.14, 51.22, "IT!"), (51.74, 51.94, "I'M"), (51.94, 52.35, "COMING!"),
]

WORDS_C3_CAL = [
    (0.00, 0.34, "WHO"), (0.34, 0.44, "THE"), (0.44, 0.60, "FUCK"), (0.60, 0.72, "DO"),
    (0.72, 0.82, "I"), (0.82, 1.22, "PLAY?!"),
    (2.62, 2.80, "NO,"), (2.80, 2.94, "DON'T"), (2.94, 3.08, "TELL"), (3.08, 3.36, "ME..."),
    (4.00, 4.10, "I"), (4.10, 4.26, "PLAY"), (4.26, 4.38, "WITH"), (4.38, 4.64, "FUCKING"), (4.64, 5.25, "CAL?!"),
    (26.32, 26.68, "FINALLY,"), (26.68, 27.04, "HERE"),
    (27.04, 27.48, "WE"), (27.48, 28.00, "GO..."),
    (30.00, 30.88, "NO"), (30.88, 32.25, "FUCKING"), (32.25, 33.40, "WAY!!"),
]

WORDS_C3_PT1 = [
    (9.85, 10.65, "WHAT?!"),
    (13.16, 13.32, "I"), (13.32, 13.44, "GOT"), (13.44, 13.68, "THE"),
    (13.68, 13.88, "WORST"), (13.88, 14.48, "ONE!!"),
    (14.58, 15.50, "SO"), (15.50, 15.82, "HANDS"), (15.82, 16.34, "DOWN"),
    (16.34, 16.86, "MY"), (16.86, 17.10, "SHIT"), (17.10, 17.32, "WAS"),
    (17.32, 17.58, "THE"), (17.58, 17.82, "WORST"), (17.82, 18.35, "ONE!!"),
]

WORDS_C3_PT2 = [
    (1.17, 1.81, "WAIT,"), (1.81, 2.01, "WHAT'D"), (2.01, 2.35, "HE SAY?!"),
    (3.86, 4.38, "SPEED"), (4.38, 4.90, "WAS"), (4.90, 5.12, "THE"),
    (5.12, 5.40, "WORST"), (5.40, 5.84, "ENDING?!"),
    (6.26, 6.42, "WHAT"), (6.42, 6.76, "ENDING"), (6.76, 6.92, "DID"),
    (6.92, 7.10, "HE"), (7.10, 7.40, "GET?!"),
    (8.12, 8.34, "WAIT,"), (8.46, 8.56, "HIS"), (8.56, 8.64, "SHIT"),
    (8.64, 8.82, "WAS"), (8.82, 8.96, "WORSE"), (8.96, 9.22, "THAN"),
    (9.22, 9.70, "MINE?!"),
    (10.64, 10.94, "HOW"), (10.94, 11.42, "DO"), (11.42, 11.98, "YOU..."),
    (11.98, 12.46, "WHAT?!"),
    (13.44, 13.64, "WAIT,"), (13.64, 13.78, "SO"), (13.78, 13.92, "Y'ALL"),
    (13.92, 14.12, "NEVER"), (14.12, 14.26, "SEEN"), (14.26, 14.44, "THAT"),
    (14.44, 15.20, "ENDING?!"),
    (20.78, 21.18, "SHIT!!"),
    (22.32, 22.46, "OH,"), (22.46, 22.72, "IT"),
    (22.72, 22.84, "WAS"), (22.84, 23.00, "THE"), (23.00, 23.60, "SAME?!"),
]


def shift_words_for_shots(word_map_items: list) -> list:
    out_words = []
    cur_t = 0.0
    for src_words, src_ss, dur, out_dur, file_shift in word_map_items:
        tw0 = src_ss - file_shift
        tw1 = tw0 + dur
        scale = out_dur / max(1e-4, dur)
        for ws, we, txt in src_words:
            c0 = max(ws, tw0)
            c1 = min(we, tw1)
            if c1 - c0 >= 0.04:
                ns = cur_t + (c0 - tw0) * scale
                ne = cur_t + (c1 - tw0) * scale
                out_words.append((round(ns, 3), round(ne, 3), txt))
        cur_t += out_dur
    return out_words


def run_timeline_render(
    clip_tag: str,
    profile_name: str,
    shots: list,
    callouts: list,
    sfx_plan: list,
    out_mp4: Path,
):
    seg_paths, word_map_items, y_windows, shot_starts_ms = [], [], [], []
    cur_t = 0.0
    for idx, shot in enumerate(shots):
        src_mp4, src_words, f_shift, ss, dur, mode, drift, whip, shake, cap_y = shot[:10]
        fcam_box = shot[10] if len(shot) > 10 else (1180, 2100, 1210, 30)
        seg_p = SEG_DIR / f"{clip_tag}_{idx}.mp4"
        out_dur = v9.render_edited_shot(
            src_mp4, ss=ss, dur=dur, mode=mode, out_seg=seg_p,
            profile_name=profile_name, drift_zoom=drift, whip_in=whip, shake_dur=shake,
            # Sharp native-friendly crops: 720x386 -> 1080x580 (1.50x) or 460x260 PiP (0.64x!)
            face_box=(720, 386, 40, 900),
            face_zoom_box=(640, 344, 80, 916),
            game_split_box=(1720, 2000, 1060, 80),
            game_full_box=(1140, 1916, 1350, 122),
            fullcam_box=fcam_box,
            fullcam_zoom_box=(1020, 1814, 1310, 120),
            use_compressor=False,
        )
        seg_paths.append(seg_p)
        word_map_items.append((src_words, ss, dur, out_dur, f_shift))
        y_windows.append((cur_t, cur_t + out_dur, cap_y))
        shot_starts_ms.append(int(round(cur_t * 1000)))
        cur_t += out_dur

    words = shift_words_for_shots(word_map_items)
    callout_overlays = []
    for item in callouts:
        if len(item) == 4 and isinstance(item[1], list):
            png_p, segs, yc, (t0, t1) = item
            v9.render_small_persistent_title_png(png_p, segs, y_center=yc, font_size=31)
            callout_overlays.append((png_p, t0, t1))
        else:
            png_p, txt, rgb, yc, t0, t1 = item
            v9.render_editorial_callout_png(png_p, txt, color=rgb, y_center=yc, font_size=46)
            callout_overlays.append((png_p, t0, t1))

    sfx_events = [
        (shot_starts_ms[int(target)] if is_shot else int(target), wav_p, vol)
        for target, wav_p, vol, is_shot in sfx_plan
    ]

    v9.assemble_context_short(
        seg_paths=seg_paths,
        words=words,
        callout_overlays=callout_overlays,
        sfx_events=sfx_events,
        out_mp4=out_mp4,
        profile_name=profile_name,
        y_windows=y_windows,
        tension_bed_wav=None,
        tension_vol=0.0,
        work_dir=WORK,
    )


def main():
    whoosh = SCRATCH / "sfx_whoosh.wav"
    boom = SCRATCH / "sfx_boom.wav"

    # ── SHORT 14 (ACTION): facecam ALWAYS live (580px sharp CAS split + 460x260 crisp PiP hall run)
    print("\n[Short 14 / V11 Action] Precinct Siege (Sharp Facecam + PiP Ambush)...", flush=True)
    c2_shots = [
        (STATION_MP4, WORDS_C2, 1.0,  1.0, 2.8, "split",        1.03, False, 0.0,  576),
        (STATION_MP4, WORDS_C2, 1.0,  5.6, 9.2, "split",        1.04, False, 0.0,  576),
        (STATION_MP4, WORDS_C2, 1.0, 18.5, 3.8, "split_zoom",   1.04, False, 0.16, 576),
        (STATION_MP4, WORDS_C2, 1.0, 30.6, 4.8, "split",        1.03, False, 0.0,  576),
        (STATION_MP4, WORDS_C2, 1.0, 35.4, 8.2, "gameplay_pip", 1.05, False, 0.14, 1390),
        (STATION_MP4, WORDS_C2, 1.0, 47.4, 6.0, "split_zoom",   1.03, False, 0.0,  576),
    ]
    c2_calls = [
        (WORK / "c2_title.png", [("ATTACKED IN ", (255, 255, 255)), ("JAIL CELL?! 🚨", (255, 85, 85))], 56, (0.0, None)),
    ]
    c2_sfx = [
        (2, boom,   0.40, True),
        (4, whoosh, 0.32, True),
        (5, whoosh, 0.30, True),
    ]
    run_timeline_render(
        "c2", "action", c2_shots, c2_calls, c2_sfx,
        OUT_DIR / "v5_kai_finale_c2_22591s-22644s.mp4",
    )

    # ── SHORT 15 (REACTION): sharp CAS Cal split -> fullcam portrait (zero half-face crop, zero flash!)
    print("\n[Short 15 / V11 Reaction] Play As Cal + Speed Worst Ending...", flush=True)
    c3_shots = [
        (CAL_MP4, WORDS_C3_CAL, 1.0,  1.0, 5.6, "split",        1.03, False, 0.0,  576),
        (CAL_MP4, WORDS_C3_CAL, 1.0, 27.0, 7.6, "split_zoom",   1.06, False, 0.0,  576),
        # Start PT1 cleanly at ss=10.6 (centered 1380) or ss=14.0 (forehead slap) -> let's use verified 1400 center!
        (PT1_MP4, WORDS_C3_PT1, 1.0, 10.2, 2.6, "fullcam",      1.03, False, 0.0, 1260, (1240, 2120, 1240, 20)),
        (PT1_MP4, WORDS_C3_PT1, 1.0, 14.0, 5.5, "fullcam_zoom", 1.04, False, 0.0, 1260),
        (PT2_MP4, WORDS_C3_PT2, 1.0,  2.1, 8.6, "fullcam",      1.03, False, 0.0, 1260),
        (PT2_MP4, WORDS_C3_PT2, 1.0, 10.7, 5.5, "fullcam_zoom", 1.04, False, 0.0, 1260),
        (PT2_MP4, WORDS_C3_PT2, 1.0, 21.4, 3.4, "fullcam_zoom", 1.06, False, 0.0, 1260),
    ]
    c3_calls = [
        (WORK / "c3_title.png", [("PLAY AS ", (255, 255, 255)), ("CAL?! ", (255, 224, 60)), ("WORST ENDING 💀", (255, 95, 95))], 56, (0.0, None)),
    ]
    c3_sfx = [
        (1, whoosh, 0.30, True),
        (2, boom,   0.42, True),
        (4, whoosh, 0.28, True),
        (6, boom,   0.38, True),
    ]
    run_timeline_render(
        "c3", "reaction", c3_shots, c3_calls, c3_sfx,
        OUT_DIR / "v5_kai_finale_c3_25545s-26681s.mp4",
    )

    print("\nSHORT 14 & SHORT 15 V11 COMPLETE!", flush=True)


if __name__ == "__main__":
    main()
