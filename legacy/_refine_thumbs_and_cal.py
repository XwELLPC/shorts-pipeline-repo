import subprocess, sys
from pathlib import Path
from faster_whisper import WhisperModel

SCRATCH = Path(r"C:\Users\premc\.gemini\antigravity\brain\009f6489-8ee6-4695-973f-0deb4f4ec8a3\scratch")
WORK_DIR = Path(r"C:\Users\premc\Videos\Shorts\work_v5_safe")
THUMB_DIR = Path(r"C:\Users\premc\Videos\Shorts\Titles_and_Thumbnails")
sys.path.insert(0, str(SCRATCH))
import viral_shorts_pipeline_v9 as v9

URL = "https://www.youtube.com/live/dSDUAAr-w_g"

# 1. Fetch 25544-25552 ("So what now? Who the fuck do I play?") 4K60 cleanly for seamless Cal hook
cal_hook = WORK_DIR / "raw_cal_full_25545_25581.mp4"
if not cal_hook.exists():
    print("Downloading 4K60 raw_cal_full_25545_25581 (36s)...", flush=True)
    v9.run_cmd([
        "yt-dlp", "--cookies-from-browser", "chrome",
        "--download-sections", "*25545-25581",
        "-f", "628+251/315+251/628+140/315+140/401+251/bv*+ba",
        "--merge-output-format", "mp4",
        "-o", str(cal_hook),
        URL,
    ])

# Audit 25545..25551 copyright safety + words
vtt_ev = v9.parse_vtt_events(SCRATCH / "kai_finale.en.vtt")
print("Cal full safety:", v9.audit_copyright_safety(cal_hook, start_sec=1.0, end_sec=36.0, vtt_events=vtt_ev, vtt_offset_sec=25545.0))

# Also get Whisper small word timestamps for 0-18s of station and 0-6s of cal_full + 24-36s
model = WhisperModel("small", compute_type="int8")
for stem, mp4, rng in [
    ("station_0_20", WORK_DIR / "raw_station_22591_22645.mp4", (0.0, 21.0)),
    ("cal_full_0_36", cal_hook, (0.0, 36.0)),
]:
    pcm = v9.extract_pcm(mp4, sr=16000, start_sec=rng[0], end_sec=rng[1])
    segs, _ = model.transcribe(pcm, language="en", word_timestamps=True, vad_filter=False)
    print(f"\n=== SMALL WORDS {stem} ===")
    for s in segs:
        if s.words:
            print("  " + " ".join(f"[{w.start:.2f}]{w.word.strip()}" for w in s.words))

# 2. Rebuild V2 clean Non-AI Thumbnails (no top pill clutter, crisp 4K fullcam faces, zero seam!)
# C1: Sky Garage 38s (hanging fighter jet + red supercar) OR exposed Penthouse 22s + sharp 4K Kai shock!
v9.generate_pro_cutout_thumbnail(
    raw_mp4=WORK_DIR / "raw_mansion_19252_19303.mp4",
    out_thumb=THUMB_DIR / "v5_kai_finale_c1_thumb.jpg",
    game_time_sec=38.0,   # Hanging fighter jet + red supercar + glowing halo ring in Sky Garage!
    face_time_sec=9.0,    # Crisp 4K Kai hyped/amazed grin/O-face from 5end_pt2 or 12s from 5end_pt1
    face_mp4=WORK_DIR / "raw_5end_pt2_26657_26690.mp4",
    face_is_fullcam=True,
    hook1="WE GOT A",
    hook2="MEGA MANSION?!",
    hook1_color=(255, 255, 255),
    hook2_color=(255, 232, 0),
    rim_color=(255, 200, 30),
    face_scale_h=880,
    face_pos_x=270,
    face_pos_y=640,
    arrow_spec=((780, 620), (490, 460), (700, 440)),
    badge_text=None,
    bg_blur=1.2,
    bg_sat=1.25,
    bg_con=1.22,
    bg_bright=1.18,
    bg_gamma=0.90,
)

# C2: Station prison cell siege — frame 41s ("Escape the precinct" dramatic neon door opening, cropped slightly higher to avoid game subs)
v9.generate_pro_cutout_thumbnail(
    raw_mp4=WORK_DIR / "raw_station_22591_22645.mp4",
    out_thumb=THUMB_DIR / "v5_kai_finale_c2_thumb.jpg",
    game_time_sec=21.5,   # Jail bars + officer confrontation!
    face_time_sec=13.0,   # Shocked hand over mouth / wide-eyed
    face_mp4=WORK_DIR / "raw_5end_pt2_26657_26690.mp4",
    face_is_fullcam=True,
    hook1="ATTACKED IN",
    hook2="JAIL CELL?!",
    hook1_color=(255, 232, 0),
    hook2_color=(255, 55, 55),
    rim_color=(255, 50, 50),
    face_scale_h=860,
    face_pos_x=290,
    face_pos_y=660,
    arrow_spec=((720, 600), (500, 500), (660, 470)),
    badge_text=None,
    bg_blur=1.1,
    bg_sat=1.35,
    bg_con=1.30,
    bg_bright=1.45,
    bg_gamma=0.78,
)

# C3: Cal stunned close-up + full 3840x2160 Kai forehead-slap (zero crop seam!)
v9.generate_pro_cutout_thumbnail(
    raw_mp4=WORK_DIR / "raw_cal_25548_25581.mp4",
    out_thumb=THUMB_DIR / "v5_kai_finale_c3_thumb.jpg",
    game_time_sec=27.5,
    game_crop="crop=1400:2160:1220:0",
    face_time_sec=14.0,
    face_mp4=WORK_DIR / "raw_5end_pt1_26597_26622.mp4",
    face_is_fullcam=True,
    hook1="PLAY AS CAL?!",
    hook2="WORST ENDING!!",
    hook1_color=(255, 232, 0),
    hook2_color=(255, 255, 255),
    rim_color=(255, 215, 0),
    face_scale_h=860,
    face_pos_x=240,
    face_pos_y=680,
    arrow_spec=((830, 560), (620, 380), (790, 370)),
    badge_text=None,
    bg_blur=1.0,
    bg_sat=1.22,
    bg_con=1.20,
    bg_bright=1.12,
    bg_gamma=0.92,
)
print("V2 Thumbnails DONE!")
