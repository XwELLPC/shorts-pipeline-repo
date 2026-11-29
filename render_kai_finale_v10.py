"""
Kai Cenat BEATING GTA 6 *FINALE* — V10 Context-Aware Pro Viral Shorts Renderer
===============================================================================
Upgrades addressing all feedback cleanly (zero cost, 0% copyright risk):
  1. Context-Driven Editing Profiles ('showcase', 'action', 'reaction'):
     - Tighter, bigger 40% facecam crop in Split Mode (`512x360` centered on Kai, crisp 3px white seam)
     - Dead air & slow pan trimming + black-fade elimination (zero dead credits black void in C3!)
     - Dynamic shot switching: Split -> Split Punch-In -> Fullscreen 9:16 Gameplay -> Fullcam Portrait
     - Optical crop drift zoom (zero zoompan jitter), whip-blur flash transitions, impact camera shake
  2. Transient Clean Callouts ONLY (no permanent box floating above Kai's head in fullcam!)
  3. Reference-Style Subtitles (FxQ6SWFp2zo DNA): crisp bold italic, semantic neon color highlights
     (green money/wins, red shock/threat, cyan subjects), adaptive Y position tracking Split vs Fullcam!
  4. Procedural stereo Whoosh / Boom / Impact / Riser + non-tonal low Tension Pulse + -12.5 LUFS mix.
"""

import sys
from pathlib import Path

SCRATCH = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRATCH))
import viral_shorts_pipeline_v9 as v9

OUT_DIR = Path.home() / "Videos" / "Shorts"
WORK = OUT_DIR / "work_v6_edited"
SEG_DIR = WORK / "v10_segs"
SEG_DIR.mkdir(parents=True, exist_ok=True)

MANSION_MP4 = WORK / "raw_mansion_19259_19304.mp4"
STATION_MP4 = WORK / "raw_station_22590_22645.mp4"
CAL_MP4     = WORK / "raw_cal_25544_25582.mp4"
PT1_MP4     = WORK / "raw_5end_pt1_26596_26623.mp4"
PT2_MP4     = WORK / "raw_5end_pt2_26656_26690.mp4"


def shift_words_for_shots(word_list: list, shot_specs: list, base_offset_sec: float = 1.0) -> list:
    """
    Map verified clip-relative timestamps (`tw`) onto stitched output timeline cleanly.
    shot_specs entries: (src_mp4, src_ss, dur, mode, drift, whip, shake, orig_tw_offset_or_None)
    Wait: for uniform single-source clips (C1/C2), `tw_in_src = tw + base_offset_sec`.
    For multi-source (C3), pass explicit `(tw_src_file_words, src_ss, dur, file_base_shift)` per shot.
    """
    out_words = []
    cur_t = 0.0
    for item in shot_specs:
        src_words, src_ss, dur, out_dur, file_shift = item
        tw0 = src_ss - file_shift
        tw1 = tw0 + dur
        scale = out_dur / max(1e-4, dur)
        for ws, we, txt in src_words:
            # Overlap with [tw0, tw1]
            c0 = max(ws, tw0)
            c1 = min(we, tw1)
            if c1 - c0 >= 0.04:
                ns = cur_t + (c0 - tw0) * scale
                ne = cur_t + (c1 - tw0) * scale
                out_words.append((round(ns, 3), round(ne, 3), txt))
        cur_t += out_dur
    return out_words


# ─── VERIFIED WORD TIMESTAMPS (stream-accurate) ───────────────────────────────

WORDS_C1 = [
    (0.10, 0.66, "SOUND"), (0.66, 1.34, "THERAPY,"), (1.34, 1.82, "ALL"), (1.82, 2.04, "THAT"),
    (2.04, 2.46, "BEAUTIFUL"), (2.46, 3.06, "STUFF."),
    (3.06, 3.84, "WELL,"), (3.84, 4.72, "LOOK"), (4.72, 5.02, "AFTER"), (5.02, 5.34, "THE"), (5.34, 5.74, "PLACE."),
    (6.76, 7.60, "WAIT,"), (7.60, 7.96, "CAN"), (7.96, 8.14, "I"), (8.14, 8.24, "SELL"), (8.24, 8.38, "MY"), (8.38, 8.85, "CARS?!"),
    (13.70, 14.30, "GIORGIO'S"), (14.30, 14.42, "HOUSE"), (14.42, 14.54, "IS"), (14.54, 14.74, "NOW"),
    (14.74, 14.94, "YOUR"), (14.94, 15.32, "SAFEHOUSE!"),
    (18.31, 18.69, "WHAT"), (18.69, 18.83, "IF"), (18.83, 18.88, "I"), (18.88, 19.01, "COULD"),
    (19.01, 19.23, "JUST"), (19.23, 19.31, "SELL"), (19.31, 19.49, "ALL"), (19.49, 19.64, "THE"),
    (19.64, 19.90, "CARS"), (19.90, 20.66, "BRO?!"),
    (22.44, 22.62, "YOUR"), (22.62, 22.92, "WARDROBE,"), (22.92, 23.18, "WEAPONS,"), (23.18, 23.68, "EQUIPMENT..."),
    (24.16, 24.50, "OH"), (24.50, 24.64, "MY"), (24.64, 24.74, "GOD,"),
    (24.74, 24.94, "WE"), (24.94, 25.14, "HAVE"), (25.14, 25.34, "A"),
    (25.34, 25.68, "MEGA"), (25.68, 25.98, "MANSION,"), (25.98, 26.45, "CHAT!"),
    (27.31, 27.51, "SHIT!"), (27.51, 27.79, "WE"), (27.79, 27.95, "GOT"), (27.95, 28.05, "A"),
    (28.05, 28.28, "MEGA"), (28.28, 28.70, "MANSION!"),
    (31.55, 31.79, "YO"), (31.79, 32.35, "BRO!!"),
    (33.82, 34.48, "NAAAAAH!!"),
    (37.74, 38.48, "NAAAAAH!!"),
    (39.46, 40.20, "DAMN!!"),
]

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


def run_timeline_render(
    clip_tag: str,
    profile_name: str,
    shots: list,
    callouts: list,
    sfx_plan: list,
    out_mp4: Path,
    tension_vol: float = 0.0,
):
    """
    shots: [(src_mp4, src_words, file_shift, ss, dur, mode, drift, whip, shake, cap_y), ...]
    callouts: [(out_png, text, rgb, y_c, t0, t1), ...]
    sfx_plan: [(shot_idx_or_time_ms, wav_path, vol, is_shot_start), ...]
    """
    prof = v9.EDIT_CONTEXT_PROFILES[profile_name]
    seg_paths = []
    word_map_items = []
    y_windows = []
    shot_starts_ms = []
    cur_t = 0.0

    for idx, shot in enumerate(shots):
        src_mp4, src_words, f_shift, ss, dur, mode, drift, whip, shake, cap_y = shot[:10]
        fcam_box = shot[10] if len(shot) > 10 else (1180, 2100, 1210, 30)
        seg_p = SEG_DIR / f"{clip_tag}_{idx}.mp4"
        out_dur = v9.render_edited_shot(
            src_mp4, ss=ss, dur=dur, mode=mode, out_seg=seg_p,
            profile_name=profile_name, drift_zoom=drift, whip_in=whip, shake_dur=shake,
            face_box=(512, 360, 72, 932),
            face_zoom_box=(412, 290, 122, 962),
            game_split_box=(1790, 1915, 1025, 120),
            game_full_box=(1140, 1916, 1350, 122),
            fullcam_box=fcam_box,
            fullcam_zoom_box=(960, 1706, 1320, 180),
            use_compressor=False,
        )
        seg_paths.append(seg_p)
        word_map_items.append((src_words, ss, dur, out_dur, f_shift))
        y_windows.append((cur_t, cur_t + out_dur, cap_y))
        shot_starts_ms.append(int(round(cur_t * 1000)))
        cur_t += out_dur

    words = shift_words_for_shots([], word_map_items)
    callout_overlays = []
    for png_p, txt, rgb, yc, t0, t1 in callouts:
        v9.render_editorial_callout_png(png_p, txt, color=rgb, y_center=yc, font_size=50)
        callout_overlays.append((png_p, t0, t1))

    sfx_events = []
    for target, wav_p, vol, is_shot_start in sfx_plan:
        t_ms = shot_starts_ms[int(target)] if is_shot_start else int(target)
        sfx_events.append((t_ms, wav_p, vol))

    tension_wav = (SCRATCH / "sfx_tension.wav") if tension_vol > 0.0 else None
    v9.assemble_context_short(
        seg_paths=seg_paths,
        words=words,
        callout_overlays=callout_overlays,
        sfx_events=sfx_events,
        out_mp4=out_mp4,
        profile_name=profile_name,
        y_windows=y_windows,
        tension_bed_wav=tension_wav,
        tension_vol=tension_vol,
        work_dir=WORK,
    )


def main():
    whoosh = SCRATCH / "sfx_whoosh.wav"
    boom = SCRATCH / "sfx_boom.wav"
    impact = SCRATCH / "sfx_impact.wav"
    riser = SCRATCH / "sfx_riser.wav"

    # ── SHORT 13 (SHOWCASE CONTEXT): MEGA MANSION REVEAL (cuts elevator + dark bedroom pauses!)
    print("\n[Short 13 / V10 Showcase] Mega Mansion & Sky Garage...", flush=True)
    # raw_mansion starts 19259s -> shift=1.0 vs WORDS_C1
    c1_shots = [
        (MANSION_MP4, WORDS_C1, 1.0,  1.0, 10.2, "split",         1.05, False, 0.0,  752),  # Opening walkout + balcony sunset ("can I sell my cars?!")
        (MANSION_MP4, WORDS_C1, 1.0, 14.3,  4.8, "gameplay_full", 1.08, True,  0.0, 1460),  # Aerial ocean mega mansion + helipad showcase!
        (MANSION_MP4, WORDS_C1, 1.0, 19.1,  2.8, "split_zoom",    1.03, False, 0.0,  752),  # Punch-in Kai: "WHAT IF I SELL ALL THE CARS BRO?!"
        (MANSION_MP4, WORDS_C1, 1.0, 24.8,  5.2, "split_zoom",    1.05, True,  0.22, 752),  # Skips bedroom pan -> "OH MY GOD WE HAVE A MEGA MANSION!"
        (MANSION_MP4, WORDS_C1, 1.0, 30.0,  3.2, "gameplay_full", 1.08, True,  0.0, 1460),  # Fullscreen Sky Garage exotic Ferrari & Jet reveal!
        (MANSION_MP4, WORDS_C1, 1.0, 33.2,  8.5, "split_zoom",    1.04, True,  0.18, 752),  # "YO BRO!! NAAAAAH!! DAMN!!"
    ]
    c1_calls = [
        (WORK / "c1_call0.png", "$50M MEGA MANSION", (255, 228, 50), 68, 0.0, 2.7),
        (WORK / "c1_call1.png", "SKY GARAGE", (85, 250, 130), 175, 23.0, 25.0),
    ]
    c1_sfx = [
        (1, whoosh, 0.36, True),
        (2, impact, 0.38, True),
        (3, boom, 0.45, True),
        (4, whoosh, 0.40, True),
        (5, impact, 0.42, True),
    ]
    run_timeline_render(
        "c1", "showcase", c1_shots, c1_calls, c1_sfx,
        OUT_DIR / "v5_kai_finale_c1_19260s-19303s.mp4",
        tension_vol=0.0,
    )

    # ── SHORT 14 (ACTION CONTEXT): ATTACKED IN JAIL CELL (cuts 12s dark dead silence!)
    print("\n[Short 14 / V10 Action] Precinct Siege Jailbreak...", flush=True)
    # raw_station starts 22590s -> shift=1.0 vs WORDS_C2
    c2_shots = [
        (STATION_MP4, WORDS_C2, 1.0,  1.0, 2.6, "split_zoom",    1.03, False, 0.25, 752),  # "OH WHAT THE F***?!" intense dark hook
        (STATION_MP4, WORDS_C2, 1.0,  5.6, 9.4, "split",         1.04, True,  0.0,  752),  # Cop flashlight + "THEY'RE ATTACKING THE STATION!"
        (STATION_MP4, WORDS_C2, 1.0, 18.6, 3.6, "split_zoom",    1.05, True,  0.30, 752),  # Door blasts open -> "HE GOT BEEF WITH EVERYBODY CHAT!"
        (STATION_MP4, WORDS_C2, 1.0, 30.8, 4.6, "split",         1.03, True,  0.0,  752),  # Skips 9s silence -> "OPEN IT UP! RECEPTION!"
        (STATION_MP4, WORDS_C2, 1.0, 35.4, 8.2, "gameplay_full", 1.07, True,  0.34, 1440), # Hallway sprint + red alarm ambush! "WHO THE F*** ARE YOU?! MOVE!"
        (STATION_MP4, WORDS_C2, 1.0, 47.4, 6.2, "split_zoom",    1.04, True,  0.22, 752),  # Skips quiet run -> "HELP ME PLEASE! I'M COMING!"
    ]
    c2_calls = [
        (WORK / "c2_call0.png", "JAIL CELL UNDER SIEGE", (255, 65, 65), 68, 0.0, 2.5),
    ]
    c2_sfx = [
        (0, impact, 0.42, True),
        (1, whoosh, 0.34, True),
        (2, boom,   0.52, True),
        (3, whoosh, 0.36, True),
        (4, boom,   0.48, True),
        (5, impact, 0.42, True),
    ]
    run_timeline_render(
        "c2", "action", c2_shots, c2_calls, c2_sfx,
        OUT_DIR / "v5_kai_finale_c2_22591s-22644s.mp4",
        tension_vol=0.065,
    )

    # ── SHORT 15 (REACTION CONTEXT): PLAY AS CAL + WORST ENDING (ZERO fade to black & ZERO head-banner!)
    print("\n[Short 15 / V10 Reaction] Play As Cal + Speed Worst Ending...", flush=True)
    # cal_mp4 shifts 1.0, pt1 shifts 1.0, pt2 shifts 1.0
    c3_shots = [
        (CAL_MP4, WORDS_C3_CAL, 1.0,  1.0, 5.6, "split",         1.04, False, 0.0,  752),  # "WHO DO I PLAY?! WITH CAL?!"
        (CAL_MP4, WORDS_C3_CAL, 1.0, 27.0, 7.6, "split_zoom",    1.07, True,  0.0,  752),  # Stops cleanly right BEFORE pitch black credits fade!
        (PT1_MP4, WORDS_C3_PT1, 1.0, 10.8, 2.4, "fullcam",       1.04, True,  0.0, 1240, (1200, 2100, 1480, 30)),  # Lean-right "WHAT?!" centered!
        (PT1_MP4, WORDS_C3_PT1, 1.0, 13.8, 5.7, "fullcam_zoom",  1.05, True,  0.22,1240),  # Tight forehead-slap punch-in! "I GOT THE WORST ONE!!"
        (PT2_MP4, WORDS_C3_PT2, 1.0,  2.1, 4.4, "fullcam",       1.03, True,  0.0, 1240),  # "WAIT WHAT'D HE SAY?! SPEED WAS THE WORST ENDING?!"
        (PT2_MP4, WORDS_C3_PT2, 1.0,  6.5, 4.2, "fullcam_zoom",  1.06, False, 0.0, 1240),  # Punch-in "HIS S*** WAS WORSE THAN MINE?!"
        (PT2_MP4, WORDS_C3_PT2, 1.0, 10.7, 5.5, "fullcam",       1.04, True,  0.0, 1240),  # "HOW DO YOU... WAIT Y'ALL NEVER SEEN THAT?!"
        (PT2_MP4, WORDS_C3_PT2, 1.0, 21.4, 3.3, "fullcam_zoom",  1.08, True,  0.18,1240),  # "S***!! OH IT WAS THE SAME?!"
    ]
    # Brief 2.4s intro hook ONLY during split gameplay (`0..2.4s`), 0 permanent banner over Kai's fullcam head!
    c3_calls = [
        (WORK / "c3_call0.png", "WORST ENDING?!", (56, 238, 255), 68, 0.0, 2.4),
    ]
    c3_sfx = [
        (1, whoosh, 0.38, True),
        (2, boom,   0.52, True),
        (3, impact, 0.40, True),
        (4, whoosh, 0.38, True),
        (6, whoosh, 0.34, True),
        (7, boom,   0.48, True),
    ]
    run_timeline_render(
        "c3", "reaction", c3_shots, c3_calls, c3_sfx,
        OUT_DIR / "v5_kai_finale_c3_25545s-26681s.mp4",
        tension_vol=0.0,
    )

    print("\nALL 3 V10 CONTEXT-EDITED SHORTS COMPLETE!", flush=True)


if __name__ == "__main__":
    main()
