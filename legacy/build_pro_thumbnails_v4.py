"""
Professional Viral Thumbnails Generator — V4 Master Final Edition
==================================================================
Key features:
  - Kai's peak expression face at top (enhanced contrast, warm skin, sharpened eyes)
  - Clean gameplay background with ZERO subtitle text peek-through
  - Vector 5-star gold wanted rating
  - Clean high-CTR badges (NO emojis / boxes!)
  - Giant 3D tilted Impact typography (-4° dynamic angle, 18px stroke, 14px 3D extrusion)
  - Emergency police strobe lighting on edges (smooth gradient, no circular cutoff)
  - Bold neon red curiosity arrow
  - Darkened lower 45% for supreme text legibility
"""

import cv2, math, subprocess
import numpy as np
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance

# ─── PATHS ───────────────────────────────────────────────────────────────────
FFMPEG_BIN = r"C:\Users\premc\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.0.2-full_build\bin"
FFMPEG  = str(Path(FFMPEG_BIN) / "ffmpeg.exe")

OUTPUT_DIR   = Path(r"C:\Users\premc\Videos\Shorts")
THUMB_DIR    = OUTPUT_DIR / "Titles_and_Thumbnails"
SCRATCH_DIR  = Path(r"C:\Users\premc\.gemini\antigravity\brain\009f6489-8ee6-4695-973f-0deb4f4ec8a3\scratch")

THUMB_DIR.mkdir(parents=True, exist_ok=True)
SCRATCH_DIR.mkdir(parents=True, exist_ok=True)

CW, CH = 1080, 1920

# ─── DRAWING HELPERS ─────────────────────────────────────────────────────────

def draw_star(draw, cx, cy, r_outer, r_inner, fill=(255, 215, 0), outline=(0, 0, 0), outline_w=3):
    points = []
    for i in range(10):
        r = r_outer if i % 2 == 0 else r_inner
        angle = i * math.pi / 5 - math.pi / 2
        x = cx + r * math.cos(angle)
        y = cy + r * math.sin(angle)
        points.append((x, y))
    draw.polygon(points, fill=fill, outline=outline, width=outline_w)

def draw_curved_arrow(draw, start, end, control, color=(255, 25, 25)):
    """Draw smooth bold arrow with curve."""
    # Bezier curve
    points = []
    steps = 30
    for i in range(steps + 1):
        t = i / steps
        x = (1 - t)**2 * start[0] + 2 * (1 - t) * t * control[0] + t**2 * end[0]
        y = (1 - t)**2 * start[1] + 2 * (1 - t) * t * control[1] + t**2 * end[1]
        points.append((x, y))

    # Draw shaft shadow and line
    for i in range(len(points) - 1):
        draw.line([points[i], points[i+1]], fill=(0, 0, 0), width=32)
    for i in range(len(points) - 1):
        draw.line([points[i], points[i+1]], fill=color, width=22)

    # Arrow head at end
    angle = math.atan2(end[1] - points[-2][1], end[0] - points[-2][0])
    head_len = 55
    head_angle = math.pi / 5.5
    p1 = (end[0] - head_len * math.cos(angle - head_angle), end[1] - head_len * math.sin(angle - head_angle))
    p2 = (end[0] - head_len * math.cos(angle + head_angle), end[1] - head_len * math.sin(angle + head_angle))
    draw.polygon([end, p1, p2], fill=color, outline=(0, 0, 0), width=5)

def draw_3d_text(d, cx, cy, text, font, fill_color, stroke_color=(0, 0, 0), stroke_w=18, shadow_depth=14):
    for depth in range(shadow_depth, 0, -2):
        d.text((cx + depth, cy + depth), text, font=font, fill=(0, 0, 0), anchor="mm")
    for ox in range(-stroke_w, stroke_w + 1, 3):
        for oy in range(-stroke_w, stroke_w + 1, 3):
            if ox * ox + oy * oy <= stroke_w * stroke_w:
                d.text((cx + ox, cy + oy), text, font=font, fill=stroke_color, anchor="mm")
    d.text((cx, cy), text, font=font, fill=fill_color, anchor="mm")

# ─── MASTER THUMBNAIL BUILDER ────────────────────────────────────────────────

def build_viral_thumbnail(clip_mp4: Path, out_thumb: Path, config: dict):
    face_t = config["face_time"]
    game_t = config["game_time"]

    face_frame = SCRATCH_DIR / f"thumb_face_{config['id']}.jpg"
    game_frame = SCRATCH_DIR / f"thumb_game_{config['id']}.jpg"

    # Extract face frame (at peak expression)
    subprocess.run([
        FFMPEG, "-y", "-ss", str(face_t), "-i", str(clip_mp4),
        "-vframes", "1", "-update", "1", "-q:v", "1", str(face_frame)
    ], check=True, capture_output=True)

    # Extract game frame (clean moment with zero subtitles)
    subprocess.run([
        FFMPEG, "-y", "-ss", str(game_t), "-i", str(clip_mp4),
        "-vframes", "1", "-update", "1", "-q:v", "1", str(game_frame)
    ], check=True, capture_output=True)

    im_face = cv2.imread(str(face_frame))
    im_game = cv2.imread(str(game_frame))

    # Top 560px is facecam, bottom 1360px is gameplay
    facecam  = im_face[0:560, 0:CW]
    gameplay = im_game[560:CH, 0:CW]

    # 1. Enhance Facecam
    face_pil = Image.fromarray(cv2.cvtColor(facecam, cv2.COLOR_BGR2RGB))
    face_pil = ImageEnhance.Color(face_pil).enhance(1.3)
    face_pil = ImageEnhance.Contrast(face_pil).enhance(1.25)
    face_pil = ImageEnhance.Sharpness(face_pil).enhance(1.4)

    # 2. Enhance Gameplay
    game_pil = Image.fromarray(cv2.cvtColor(gameplay, cv2.COLOR_BGR2RGB))
    game_pil = ImageEnhance.Color(game_pil).enhance(1.35)
    game_pil = ImageEnhance.Contrast(game_pil).enhance(1.25)

    # 3. Assemble canvas
    canvas = Image.new("RGB", (CW, CH))
    canvas.paste(face_pil, (0, 0))
    canvas.paste(game_pil, (0, 560))

    # Feathered boundary divider at y=560
    div_grad = Image.new("RGBA", (CW, 100), (0, 0, 0, 0))
    ddraw = ImageDraw.Draw(div_grad)
    for y in range(100):
        a = int(220 * math.sin(y / 100 * math.pi))
        ddraw.line([(0, y), (CW, y)], fill=(0, 0, 0, a))
    canvas.paste(div_grad, (0, 510), div_grad)

    ldraw = ImageDraw.Draw(canvas)
    acc_col = config.get("accent_color", (255, 215, 0))
    ldraw.line([(0, 560), (CW, 560)], fill=(0, 0, 0), width=6)
    ldraw.line([(0, 560), (CW, 560)], fill=acc_col, width=3)

    # 4. Smooth Emergency Strobe Lighting (if enabled)
    if config.get("police_sirens"):
        siren = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
        sdraw = ImageDraw.Draw(siren)
        # Red glow left side (smooth horizontal gradient)
        for x in range(320):
            alpha = int(140 * (1 - x / 320) ** 1.5)
            sdraw.line([(x, 560), (x, CH)], fill=(255, 20, 20, alpha))
        # Blue glow right side (smooth horizontal gradient)
        for x in range(320):
            alpha = int(140 * (1 - x / 320) ** 1.5)
            sdraw.line([(CW - 1 - x, 560), (CW - 1 - x, CH)], fill=(0, 130, 255, alpha))
        canvas.paste(siren, (0, 0), siren)

    # 5. Vignette & Lower 45% dark gradient
    grad_layer = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(grad_layer)
    grad_start = int(CH * 0.50)
    for y in range(grad_start, CH):
        prog = (y - grad_start) / (CH - grad_start)
        alpha = int(240 * (prog ** 1.25))
        gdraw.line([(0, y), (CW, y)], fill=(0, 0, 0, min(alpha, 240)))
    canvas.paste(grad_layer, (0, 0), grad_layer)

    # 6. Build Tilted Graphic & Text Layer
    f_hook  = ImageFont.truetype("C:/Windows/Fonts/impact.ttf", config.get("hook_size", 132))
    f_sub   = ImageFont.truetype("C:/Windows/Fonts/impact.ttf", config.get("sub_size", 60))
    f_badge = ImageFont.truetype("C:/Windows/Fonts/ariblk.ttf", 36)

    banner_layer = Image.new("RGBA", (CW, 950), (0, 0, 0, 0))
    bdraw = ImageDraw.Draw(banner_layer)

    # Badge (Clean ASCII, NO emoji boxes!)
    badge_text = config["badge"]
    dt = ImageDraw.Draw(banner_layer)
    bbox = dt.textbbox((0, 0), badge_text, font=f_badge)
    bw = (bbox[2] - bbox[0]) + 52
    bh = (bbox[3] - bbox[1]) + 24
    bx = (CW - bw) // 2
    by = 20
    badge_bg = config.get("badge_bg", (220, 20, 20))
    badge_fg = config.get("badge_fg", (255, 255, 255))
    bdraw.rounded_rectangle([(bx, by), (bx + bw, by + bh)], radius=12, fill=badge_bg, outline=(255, 255, 255), width=3)
    bdraw.text((CW // 2, by + bh // 2), badge_text, font=f_badge, fill=badge_fg, anchor="mm")

    # Vector Gold Stars (if enabled)
    curr_y = by + bh + 45
    if config.get("draw_stars"):
        star_start_x = CW // 2 - (5 * 75) // 2 + 37
        for si in range(5):
            draw_star(bdraw, star_start_x + si * 75 + 4, curr_y + 4, 30, 14, fill=(0, 0, 0), outline=(0, 0, 0), outline_w=4)
            draw_star(bdraw, star_start_x + si * 75, curr_y, 30, 14, fill=(255, 215, 0), outline=(0, 0, 0), outline_w=3)
        curr_y += 75

    # Hook Line 1
    curr_y += 85
    draw_3d_text(bdraw, CW // 2, curr_y, config["hook1"], f_hook,
                 fill_color=config.get("hook1_color", (255, 230, 0)), stroke_w=18, shadow_depth=14)

    # Hook Line 2
    if "hook2" in config:
        curr_y += 135
        draw_3d_text(bdraw, CW // 2, curr_y, config["hook2"], f_hook,
                     fill_color=config.get("hook2_color", (255, 255, 255)), stroke_w=18, shadow_depth=14)

    # Sub-hook in Pill Banner
    curr_y += 115
    sub_text = config["sub_hook"]
    s_box = dt.textbbox((0, 0), sub_text, font=f_sub)
    sw = (s_box[2] - s_box[0]) + 44
    sh = (s_box[3] - s_box[1]) + 22
    sx = (CW - sw) // 2
    sy = curr_y - sh // 2
    sub_bg = config.get("sub_bg", (255, 215, 0))
    sub_fg = config.get("sub_fg", (0, 0, 0))
    bdraw.rounded_rectangle([(sx, sy), (sx + sw, sy + sh)], radius=10, fill=sub_bg, outline=(0, 0, 0), width=4)
    bdraw.text((CW // 2, curr_y), sub_text, font=f_sub, fill=sub_fg, anchor="mm")

    # Rotate Banner by -3.5°
    tilt = config.get("tilt", -3.5)
    banner_rot = banner_layer.rotate(tilt, resample=Image.Resampling.BICUBIC, expand=False)
    canvas.paste(banner_rot, (0, config.get("banner_y", 880)), banner_rot)

    # Draw Curved Curiosity Arrow if enabled
    if config.get("draw_arrow"):
        arrow_layer = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
        adraw = ImageDraw.Draw(arrow_layer)
        draw_curved_arrow(adraw, config["arrow_start"], config["arrow_end"], config["arrow_control"])
        canvas.paste(arrow_layer, (0, 0), arrow_layer)

    # Save final high-impact thumbnail
    canvas.save(out_thumb, quality=97)
    print(f"  ✓ MASTER THUMBNAIL SAVED: {out_thumb.name}")

# ─── CONFIGURATIONS ──────────────────────────────────────────────────────────

CONFIGS = [
    {
        "id": "c1",
        "mp4": OUTPUT_DIR / "v3_kai_day1_c1_7810s-7865s.mp4",
        "thumb": THUMB_DIR / "v3_kai_day1_c1_thumb.jpg",
        "face_time": 36,   # Peak shocked face falling back
        "game_time": 32,   # Clean gameplay moment with zero subtitles
        "police_sirens": True,
        "draw_stars": True,
        "badge": "5-STAR WANTED LEVEL",
        "badge_bg": (220, 20, 20),
        "badge_fg": (255, 255, 255),
        "hook1": "5-STAR",
        "hook1_color": (255, 230, 0),
        "hook2": "WANTED?!",
        "hook2_color": (255, 255, 255),
        "sub_hook": "KAI FALLS OUT HIS CHAIR!",
        "sub_bg": (255, 215, 0),
        "sub_fg": (0, 0, 0),
        "banner_y": 860,
        "accent_color": (255, 40, 40),
    },
    {
        "id": "c2",
        "mp4": OUTPUT_DIR / "v3_kai_day1_c2_2930s-2985s.mp4",
        "thumb": THUMB_DIR / "v3_kai_day1_c2_thumb.jpg",
        "face_time": 14,   # Kai shouting "CHAT IT'S GETTING REAL BRO!"
        "game_time": 26,   # Clean exterior NPC scene with zero subtitles
        "draw_arrow": True,
        "arrow_start": (880, 830),
        "arrow_end": (320, 710),
        "arrow_control": (600, 750),
        "badge": "UNBELIEVABLE NPC",
        "badge_bg": (255, 200, 0),
        "badge_fg": (0, 0, 0),
        "hook1": "WEIRDEST NPC",
        "hook1_color": (255, 230, 0),
        "hook2": "EVER?!",
        "hook2_color": (255, 255, 255),
        "sub_hook": "VICE CITY IS COOKED!",
        "sub_bg": (220, 20, 20),
        "sub_fg": (255, 255, 255),
        "banner_y": 880,
        "accent_color": (255, 200, 0),
    },
    {
        "id": "c3",
        "mp4": OUTPUT_DIR / "v3_kai_day1_c3_11000s-11055s.mp4",
        "thumb": THUMB_DIR / "v3_kai_day1_c3_thumb.jpg",
        "face_time": 50,   # Kai shouting in disbelief
        "game_time": 35,   # Clean intense gameplay scene with zero subtitles
        "police_sirens": True,
        "badge": "BRUTAL GTA 6 COMBAT",
        "badge_bg": (220, 20, 20),
        "badge_fg": (255, 255, 255),
        "hook1": "THEY ATTACKED",
        "hook1_color": (255, 255, 255),
        "hook2": "LUCIA?!",
        "hook2_color": (255, 40, 40),
        "sub_hook": "KAI CANNOT BELIEVE THIS!",
        "sub_bg": (255, 215, 0),
        "sub_fg": (0, 0, 0),
        "banner_y": 880,
        "accent_color": (255, 40, 40),
    },
]

def main():
    print("=" * 70)
    print("  GENERATING V4 MASTER FINAL THUMBNAILS FOR KAI CENAT CLIPS")
    print("=" * 70)
    for cfg in CONFIGS:
        print(f"\nProcessing {cfg['id'].upper()}...")
        build_viral_thumbnail(cfg["mp4"], cfg["thumb"], cfg)
    print("\n" + "=" * 70)
    print("  ALL 3 MASTER THUMBNAILS COMPLETED!")
    print("=" * 70)

if __name__ == "__main__":
    main()
