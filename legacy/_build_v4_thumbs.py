import sys
from pathlib import Path

SCRATCH = Path(r"C:\Users\premc\.gemini\antigravity\brain\009f6489-8ee6-4695-973f-0deb4f4ec8a3\scratch")
WORK_DIR = Path(r"C:\Users\premc\Videos\Shorts\work_v5_safe")
THUMB_DIR = Path(r"C:\Users\premc\Videos\Shorts\Titles_and_Thumbnails")
sys.path.insert(0, str(SCRATCH))
import viral_shorts_pipeline_v9 as v9

# C1: Clean Sky Garage w/ hanging fighter jet + red supercar on left, crisp eyes-open hype Kai right,
# point arrow right at the red Ferrari/Lambo or skip arrow cleanly -> pointing at hanging jet wing/nose
v9.generate_pro_cutout_thumbnail(
    raw_mp4=WORK_DIR / "raw_mansion_19252_19303.mp4",
    out_thumb=THUMB_DIR / "v5_kai_finale_c1_thumb.jpg",
    game_time_sec=38.0,
    game_crop="crop=1080:1920:1180:120",
    face_time_sec=17.0,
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
    arrow_spec=((190, 920), (145, 1140), (120, 1020)),  # Points cleanly at the glowing red supercar!
    badge_text=None,
    bg_blur=0.8,
    bg_sat=1.28,
    bg_con=1.22,
    bg_bright=1.24,
    bg_gamma=0.88,
)

# C2: Station attack 41.5s bright pink/amber doorway escape shootout, Kai right, arrow pointing left to gunman in neon doorway!
v9.generate_pro_cutout_thumbnail(
    raw_mp4=WORK_DIR / "raw_station_22591_22645.mp4",
    out_thumb=THUMB_DIR / "v5_kai_finale_c2_thumb.jpg",
    game_time_sec=41.5,
    game_crop="crop=1080:1760:1150:80",   # Crops above bottom game subtitles while keeping bright doorway gunman + red neon door!
    face_time_sec=5.0,
    face_mp4=WORK_DIR / "raw_5end_pt2_26657_26690.mp4",
    face_is_fullcam=True,
    hook1="ATTACKED IN",
    hook2="JAIL CELL?!",
    hook1_color=(255, 232, 0),
    hook2_color=(255, 55, 55),
    rim_color=(255, 50, 50),
    face_scale_h=840,
    face_pos_x=330,
    face_pos_y=700,
    arrow_spec=((290, 410), (575, 575), (430, 380)),  # Points cleanly onto the bright neon doorway gunman!
    badge_text=None,
    bg_blur=0.8,
    bg_sat=1.32,
    bg_con=1.25,
    bg_bright=1.35,
    bg_gamma=0.82,
)

# C3: Cal staring directly at camera at 29.2s (25545+29.2=25574.2s before fade!), Kai forehead slap bottom-right!
v9.generate_pro_cutout_thumbnail(
    raw_mp4=WORK_DIR / "raw_cal_full_25545_25581.mp4",
    out_thumb=THUMB_DIR / "v5_kai_finale_c3_thumb.jpg",
    game_time_sec=29.2,
    game_crop="crop=1200:1920:1240:120",  # Slight left shift so Cal sits left-center nicely clear of Kai!
    face_time_sec=14.0,
    face_mp4=WORK_DIR / "raw_5end_pt1_26597_26622.mp4",
    face_is_fullcam=True,
    hook1="PLAY AS CAL?!",
    hook2="WORST ENDING!!",
    hook1_color=(255, 232, 0),
    hook2_color=(255, 255, 255),
    rim_color=(255, 215, 0),
    face_scale_h=780,
    face_pos_x=340,
    face_pos_y=780,
    arrow_spec=((140, 550), (460, 620), (240, 430)),  # Points cleanly from left dark frame onto Cal's stunned eyes!
    badge_text=None,
    bg_blur=0.8,
    bg_sat=1.24,
    bg_con=1.20,
    bg_bright=1.18,
    bg_gamma=0.90,
)
print("V4 Thumbnails DONE!")
