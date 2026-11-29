import subprocess, sys
from pathlib import Path

SCRATCH = Path(r"C:\Users\premc\.gemini\antigravity\brain\009f6489-8ee6-4695-973f-0deb4f4ec8a3\scratch")
WORK_DIR = Path(r"C:\Users\premc\Videos\Shorts\work_v5_safe")
THUMB_DIR = Path(r"C:\Users\premc\Videos\Shorts\Titles_and_Thumbnails")
sys.path.insert(0, str(SCRATCH))
import viral_shorts_pipeline_v9 as v9

# Extract 2 candidate faces (5end1 15s/17s) to make sure c1 & c2 faces are razor-sharp eyes-open shock
for nm, mp4, ts in [
    ("f_5end1_15", WORK_DIR / "raw_5end_pt1_26597_26622.mp4", 15.0),
    ("f_5end1_17", WORK_DIR / "raw_5end_pt1_26597_26622.mp4", 17.0),
    ("f_5end2_05", WORK_DIR / "raw_5end_pt2_26657_26690.mp4", 5.0),
]:
    subprocess.run([v9.FFMPEG, "-y", "-ss", str(ts), "-i", str(mp4), "-vf", "scale=640:360", "-vframes", "1", "-q:v", "2", str(WORK_DIR / "thumb_picks" / f"{nm}.jpg")], capture_output=True)

# V3 Thumbnails: Zero letterbox bars (crop height=1920, y=120), seamless torso feather, crisp subject composition
# C1: Sky Garage w/ hanging fighter jet + red supercar on left, crisp eyes-open hype Kai (17s of 5end1) on right
v9.generate_pro_cutout_thumbnail(
    raw_mp4=WORK_DIR / "raw_mansion_19252_19303.mp4",
    out_thumb=THUMB_DIR / "v5_kai_finale_c1_thumb.jpg",
    game_time_sec=38.0,
    game_crop="crop=1080:1920:1200:120",  # Shows BOTH red Lambo/Ferrari bumper left & hanging jet center, ZERO letterbox bars!
    face_time_sec=17.0,                   # Excited shocked eyes-wide mouth-open 4K face!
    face_mp4=WORK_DIR / "raw_5end_pt1_26597_26622.mp4",
    face_is_fullcam=True,
    hook1="WE GOT A",
    hook2="MEGA MANSION?!",
    hook1_color=(255, 255, 255),
    hook2_color=(255, 232, 0),
    rim_color=(255, 200, 30),
    face_scale_h=840,
    face_pos_x=310,
    face_pos_y=700,
    arrow_spec=((780, 560), (490, 620), (680, 480)),  # Points cleanly into the hanging jet under the ceiling ring light!
    badge_text=None,
    bg_blur=1.0,
    bg_sat=1.28,
    bg_con=1.22,
    bg_bright=1.22,
    bg_gamma=0.88,
)

# C2: Precinct Siege — jail bars + female cop facing Jason, zero letterbox bars, wide-eyed 5end2 5s tense/shocked Kai
v9.generate_pro_cutout_thumbnail(
    raw_mp4=WORK_DIR / "raw_station_22591_22645.mp4",
    out_thumb=THUMB_DIR / "v5_kai_finale_c2_thumb.jpg",
    game_time_sec=21.5,
    game_crop="crop=1080:1920:1360:120",  # Zero letterbox bars, jail bars + cop on right/center
    face_time_sec=5.0,                    # Intense "WAIT WHAT?!" wide-eyed 4K face from 5end2 5s!
    face_mp4=WORK_DIR / "raw_5end_pt2_26657_26690.mp4",
    face_is_fullcam=True,
    hook1="ATTACKED IN",
    hook2="JAIL CELL?!",
    hook1_color=(255, 232, 0),
    hook2_color=(255, 55, 55),
    rim_color=(255, 50, 50),
    face_scale_h=860,
    face_pos_x=290,
    face_pos_y=690,
    arrow_spec=((340, 420), (740, 620), (540, 360)),  # Points cleanly at armed cop outside bars!
    badge_text=None,
    bg_blur=0.9,
    bg_sat=1.35,
    bg_con=1.28,
    bg_bright=1.42,
    bg_gamma=0.78,
)

# C3: Cal stunned 4K frame (no letterbox bars!) + Kai forehead-slap at bottom-right so Cal's face is 100% uncovered!
v9.generate_pro_cutout_thumbnail(
    raw_mp4=WORK_DIR / "raw_cal_full_25545_25581.mp4",
    out_thumb=THUMB_DIR / "v5_kai_finale_c3_thumb.jpg",
    game_time_sec=30.5,                   # 25545 + 30.5 = 25575.5s: Cal staring straight down into laptop screen!
    game_crop="crop=1200:1920:1320:120",  # Zero letterbox bars!
    face_time_sec=14.0,
    face_mp4=WORK_DIR / "raw_5end_pt1_26597_26622.mp4",
    face_is_fullcam=True,
    hook1="PLAY AS CAL?!",
    hook2="WORST ENDING!!",
    hook1_color=(255, 232, 0),
    hook2_color=(255, 255, 255),
    rim_color=(255, 215, 0),
    face_scale_h=780,
    face_pos_x=320,
    face_pos_y=780,
    arrow_spec=((830, 560), (560, 420), (770, 390)),  # Points cleanly to Cal's stunned eyes!
    badge_text=None,
    bg_blur=0.9,
    bg_sat=1.22,
    bg_con=1.20,
    bg_bright=1.12,
    bg_gamma=0.92,
)
print("V3 Thumbnails DONE!")
