import sys
from pathlib import Path

SCRATCH = Path(r"C:\Users\premc\.gemini\antigravity\brain\009f6489-8ee6-4695-973f-0deb4f4ec8a3\scratch")
WORK_DIR = Path(r"C:\Users\premc\Videos\Shorts\work_v5_safe")
THUMB_DIR = Path(r"C:\Users\premc\Videos\Shorts\Titles_and_Thumbnails")
sys.path.insert(0, str(SCRATCH))
import viral_shorts_pipeline_v9 as v9

# 1. Generate free SFX assets
v9.generate_sfx_wav(SCRATCH / "sfx_whoosh.wav", kind="whoosh")
v9.generate_sfx_wav(SCRATCH / "sfx_boom.wav", kind="boom")

# 2. Generate crisp in-video context title banner PNGs (Hero + Persistent Compact)
v9.render_title_banner_png(
    WORK_DIR / "banner_c1_hero.png",
    [("KAI UNLOCKS A ", (255, 255, 255)), ("MEGA MANSION ", (255, 224, 0)), ("🏰🔥", (255, 255, 255))],
    [("PENTHOUSE HELIPAD + SKY GARAGE IN GTA 6", (220, 232, 250))],
    y_center=562,
    border_color=(255, 220, 0, 245),
    font_size=42,
)
v9.render_title_banner_png(
    WORK_DIR / "banner_c1_slim.png",
    [("GTA 6 ", (255, 224, 0)), ("MEGA MANSION & SKY GARAGE ", (255, 255, 255)), ("🏰", (255, 255, 255))],
    None,
    y_center=556,
    border_color=(255, 220, 0, 220),
    font_size=34,
    compact=True,
)

v9.render_title_banner_png(
    WORK_DIR / "banner_c2_hero.png",
    [("LOCKED UP WHILE ", (255, 255, 255)), ("STATION ATTACKED ", (255, 65, 65)), ("🚨💥", (255, 255, 255))],
    [("\"HE GOT BEEF WITH EVERYBODY CHAT!!\"", (230, 238, 250))],
    y_center=562,
    border_color=(255, 65, 65, 245),
    font_size=40,
)
v9.render_title_banner_png(
    WORK_DIR / "banner_c2_slim.png",
    [("PRISON CELL ", (255, 70, 70)), ("UNDER SIEGE IN GTA 6 ", (255, 255, 255)), ("🚨", (255, 255, 255))],
    None,
    y_center=556,
    border_color=(255, 65, 65, 220),
    font_size=34,
    compact=True,
)

v9.render_title_banner_png(
    WORK_DIR / "banner_c3_hero.png",
    [("WORST ENDING?! ", (255, 224, 0)), ("PLAYING AS CAL ", (255, 255, 255)), ("😭💀", (255, 255, 255))],
    [("WAIT... SPEED GOT THE WORST ONE TOO?!", (255, 190, 80))],
    y_center=562,
    border_color=(255, 220, 0, 245),
    font_size=42,
)
v9.render_title_banner_png(
    WORK_DIR / "banner_c3_slim.png",
    [("WORST GTA 6 ENDING: ", (255, 224, 0)), ("CAL + SPEED REACTION ", (255, 255, 255)), ("😭", (255, 255, 255))],
    None,
    y_center=556,
    border_color=(255, 220, 0, 220),
    font_size=34,
    compact=True,
)

# 3. Generate Real-Frame Non-AI Photoshop-style Thumbnails
# Note: Pass face_mp4 via raw_mp4 when face & game are from same clip, or extract peak frame first.
# C1: Mansion 22s exterior / 38s sky-garage + Kai 30s hand-over-mouth shock
v9.generate_pro_cutout_thumbnail(
    raw_mp4=WORK_DIR / "raw_mansion_19252_19303.mp4",
    out_thumb=THUMB_DIR / "v5_kai_finale_c1_thumb.jpg",
    game_time_sec=22.0,
    face_time_sec=30.0,
    hook1="WE GOT A",
    hook2="MEGA MANSION?!",
    hook1_color=(255, 255, 255),
    hook2_color=(255, 232, 0),
    rim_color=(255, 215, 0),
    face_scale_h=880,
    face_pos_x=310,
    face_pos_y=570,
    arrow_spec=((840, 560), (490, 405), (710, 410)),
    badge_text="GTA 6 SAFEHOUSE",
    badge_bg=(20, 140, 235),
    bg_blur=1.4,
)

# C2: Station attack 22s (clean bars + officer + dramatic beam) + Kai 22s tense/shocked
v9.generate_pro_cutout_thumbnail(
    raw_mp4=WORK_DIR / "raw_station_22591_22645.mp4",
    out_thumb=THUMB_DIR / "v5_kai_finale_c2_thumb.jpg",
    game_time_sec=22.0,
    face_time_sec=22.0,
    hook1="ATTACKED IN",
    hook2="JAIL CELL?!",
    hook1_color=(255, 232, 0),
    hook2_color=(255, 65, 65),
    rim_color=(255, 55, 55),
    face_scale_h=880,
    face_pos_x=330,
    face_pos_y=585,
    arrow_spec=((840, 600), (540, 480), (740, 470)),
    badge_text="PRECINCT SIEGE",
    badge_bg=(215, 25, 25),
    bg_blur=1.3,
    bg_sat=1.28,
)

# C3: Cal stunned 27s game frame + Kai 4K fullscreen forehead slap!
# Let's temporarily merge or extract 5end_pt1 14s face frame directly: wait generate_pro_cutout_thumbnail reads raw_mp4 for both;
# let's extract cal 27s + 5end_pt1 14s via a clean helper or pass cal and check if cal 13s/27s or 5end_pt1 14s is sharper.
# Better yet, add optional `face_mp4` parameter cleanly, OR test cal face + compare! Let's inspect 5end_pt1 14s cutout on cal 27s bg cleanly here.
import cv2, subprocess
from PIL import Image
tmp_g = WORK_DIR / "_c3_g.png"
tmp_f = WORK_DIR / "_c3_f.png"
v9.run_cmd([v9.FFMPEG, "-y", "-ss", "27.0", "-i", str(WORK_DIR / "raw_cal_25548_25581.mp4"), "-vf", "crop=1215:2160:1312:0,scale=1080:1920:flags=lanczos", "-vframes", "1", str(tmp_g)])
v9.run_cmd([v9.FFMPEG, "-y", "-ss", "14.0", "-i", str(WORK_DIR / "raw_5end_pt1_26597_26622.mp4"), "-vf", "crop=2100:1300:870:120", "-vframes", "1", str(tmp_f)])
bg = Image.open(tmp_g).convert("RGB")
from PIL import ImageEnhance, ImageDraw, ImageFilter, ImageFont
import numpy as np
bg = ImageEnhance.Color(bg).enhance(1.22)
bg = ImageEnhance.Contrast(bg).enhance(1.20)
bg = ImageEnhance.Sharpness(bg).enhance(1.16)
canvas = bg.convert("RGBA")

scrim = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
sd = ImageDraw.Draw(scrim)
for y in range(1180, 1920):
    prog = (y - 1180) / (1920 - 1180)
    sd.line([(0, y), (1080, y)], fill=(6, 6, 12, int(235 * (prog ** 1.35))))
canvas = Image.alpha_composite(canvas, scrim)

cut = v9.cutout_person_u2net(cv2.imread(str(tmp_f)))
bb = cut.getbbox()
if bb:
    cut = cut.crop(bb)
face_h = 840
new_w = int(cut.size[0] * (face_h / cut.size[1]))
cut = cut.resize((new_w, face_h), Image.Resampling.LANCZOS)
r, g, b, a = cut.split()
cut_rgb = ImageEnhance.Contrast(Image.merge("RGB", (r, g, b))).enhance(1.14).filter(ImageFilter.UnsharpMask(radius=1.5, percent=110))
cut = Image.merge("RGBA", (*cut_rgb.split(), a))

fx, fy = 260, 620
pad = 70
layer_rim = Image.new("RGBA", (new_w + pad*2, face_h + pad*2), (0, 0, 0, 0))
rim_a = a.filter(ImageFilter.MaxFilter(17)).filter(ImageFilter.GaussianBlur(12))
rim_f = Image.new("RGBA", cut.size, (255, 215, 0, 145))
rim_f.putalpha(rim_a.point(lambda p: int(p * 0.55)))
sh_f = Image.new("RGBA", cut.size, (0, 0, 0, 210))
sh_f.putalpha(a.filter(ImageFilter.GaussianBlur(15)).point(lambda p: int(p * 0.85)))
layer_rim.paste(sh_f, (pad - 12, pad + 16), sh_f)
layer_rim.paste(rim_f, (pad, pad), rim_f)
canvas.paste(layer_rim, (fx - pad, fy - pad), layer_rim)
canvas.paste(cut, (fx, fy), cut)

torso_fade = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
td = ImageDraw.Draw(torso_fade)
for y in range(1320, 1920):
    prog = (y - 1320) / (1920 - 1320)
    td.line([(0, y), (1080, y)], fill=(5, 5, 10, int(238 * (prog ** 1.45))))
canvas = Image.alpha_composite(canvas, torso_fade)

al = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
v9.draw_curved_arrow_pil(ImageDraw.Draw(al), (790, 650), (590, 480), (740, 480))
canvas = Image.alpha_composite(canvas, al)

bd = ImageDraw.Draw(canvas)
f_bd = ImageFont.truetype(v9.FONT_ARIBLK, 40)
bt = "WORST GTA 6 ENDING"
tbb = bd.textbbox((0, 0), bt, font=f_bd)
bw, bh = (tbb[2]-tbb[0])+54, (tbb[3]-tbb[1])+26
bx, by = (1080-bw)//2, 74
bd.rounded_rectangle([(bx, by), (bx+bw, by+bh)], radius=14, fill=(215, 22, 22), outline=(255, 255, 255), width=4)
bd.text((540, by+bh//2), bt, font=f_bd, fill=(255, 255, 255), anchor="mm")

v9.draw_clean_3d_headline(canvas, "PLAY AS CAL?!", "SPEED GOT WORSE?!", {"hook1_col": (255, 232, 0), "hook2_col": (255, 255, 255), "tilt": -2.5}, y_anchor=1535)
canvas.convert("RGB").save(THUMB_DIR / "v5_kai_finale_c3_thumb.jpg", quality=96)
print("OK All 3 non-AI thumbnails & 6 title banners generated!")
