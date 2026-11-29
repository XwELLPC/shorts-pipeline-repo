"""
Master Viral Thumbnails Generator — V5 Next-Level Edition
=========================================================
Features:
  - 100% Full-bleed cinematic 1080x1920 gameplay background (NO split screen!)
  - Golden Neon Reactor Viewport Badge for Kai's face (huge, sharp, enhanced, zero bedroom clutter)
  - High-impact 3D tilted typography (-3.5° dynamic angle, 18px stroke, 14px 3D block shadow)
  - Custom vector 5-star wanted ratings & curiosity elements
  - Emergency police strobe lighting & cinematic color grading
  - Ultra-high contrast and legibility on mobile screens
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

# ─── HELPERS ─────────────────────────────────────────────────────────────────

def build_kai_reactor_badge(face_img_path: Path, size=480, rim_color=(255, 220, 0)) -> Image.Image:
    """Creates a circular reactor badge with 3D gold/neon rim for Kai's face."""
    im = Image.open(face_img_path).convert("RGB")
    # Tightly crop face center (from 560x680 webcam crop)
    w, h = im.size
    # Center face crop
    cx, cy = int(w * 0.50), int(h * 0.48)
    half = int(min(w, h) * 0.38)
    face_tight = im.crop((cx - half, cy - half, cx + half, cy + half))
    face_tight = face_tight.resize((size, size), Image.Resampling.LANCZOS)

    # Color boost
    face_tight = ImageEnhance.Color(face_tight).enhance(1.35)
    face_tight = ImageEnhance.Contrast(face_tight).enhance(1.25)
    face_tight = ImageEnhance.Sharpness(face_tight).enhance(1.4)

    # Circular mask
    mask_circle = Image.new("L", (size, size), 0)
    mdraw = ImageDraw.Draw(mask_circle)
    mdraw.ellipse([(8, 8), (size - 8, size - 8)], fill=255)
    mask_feather = mask_circle.filter(ImageFilter.GaussianBlur(2))

    kai_circle = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    kai_circle.paste(face_tight, (0, 0), mask_feather)

    # 3D glowing border
    pad = 30
    total = size + pad * 2
    border_img = Image.new("RGBA", (total, total), (0, 0, 0, 0))
    bdraw = ImageDraw.Draw(border_img)

    # Outer neon glow
    for r in range(25, 0, -2):
        alpha = int(120 * (1 - r / 25) ** 1.5)
        bdraw.ellipse([(pad - r, pad - r), (pad + size + r, pad + size + r)],
                      outline=(rim_color[0], rim_color[1], rim_color[2], alpha), width=3)
    # Solid black outer rim
    bdraw.ellipse([(pad - 2, pad - 2), (pad + size + 2, pad + size + 2)], outline=(0, 0, 0), width=10)
    # Solid colored inner rim
    bdraw.ellipse([(pad, pad), (pad + size, pad + size)], outline=rim_color, width=6)

    # Drop shadow
    shadow_mask = mask_circle.filter(ImageFilter.MaxFilter(21)).filter(ImageFilter.GaussianBlur(15))
    shadow = Image.new("RGBA", (total, total), (0, 0, 0, 0))
    shadow.paste(Image.new("RGBA", (size, size), (0, 0, 0, 200)), (pad + 8, pad + 12), shadow_mask)

    # Assemble
    final_badge = Image.new("RGBA", (total, total), (0, 0, 0, 0))
    final_badge.paste(shadow, (0, 0), shadow)
    final_badge.paste(border_img, (0, 0), border_img)
    final_badge.paste(kai_circle, (pad, pad), kai_circle)

    return final_badge

def draw_star(draw, cx, cy, r_outer, r_inner, fill=(255, 215, 0), outline=(0, 0, 0), outline_w=3):
    points = []
    for i in range(10):
        r = r_outer if i % 2 == 0 else r_inner
        angle = i * math.pi / 5 - math.pi / 2
        x = cx + r * math.cos(angle)
        y = cy + r * math.sin(angle)
        points.append((x, y))
    draw.polygon(points, fill=fill, outline=outline, width=outline_w)

def draw_3d_text(d, cx, cy, text, font, fill_color, stroke_color=(0, 0, 0), stroke_w=18, shadow_depth=14):
    for depth in range(shadow_depth, 0, -2):
        d.text((cx + depth, cy + depth), text, font=font, fill=(0, 0, 0), anchor="mm")
    for ox in range(-stroke_w, stroke_w + 1, 3):
        for oy in range(-stroke_w, stroke_w + 1, 3):
            if ox * ox + oy * oy <= stroke_w * stroke_w:
                d.text((cx + ox, cy + oy), text, font=font, fill=stroke_color, anchor="mm")
    d.text((cx, cy), text, font=font, fill=fill_color, anchor="mm")

def draw_curved_arrow(draw, start, end, control, color=(255, 25, 25)):
    points = []
    steps = 30
    for i in range(steps + 1):
        t = i / steps
        x = (1 - t)**2 * start[0] + 2 * (1 - t) * t * control[0] + t**2 * end[0]
        y = (1 - t)**2 * start[1] + 2 * (1 - t) * t * control[1] + t**2 * end[1]
        points.append((x, y))
    for i in range(len(points) - 1):
        draw.line([points[i], points[i+1]], fill=(0, 0, 0), width=32)
    for i in range(len(points) - 1):
        draw.line([points[i], points[i+1]], fill=color, width=22)
    angle = math.atan2(end[1] - points[-2][1], end[0] - points[-2][0])
    head_len = 55
    head_angle = math.pi / 5.5
    p1 = (end[0] - head_len * math.cos(angle - head_angle), end[1] - head_len * math.sin(angle - head_angle))
    p2 = (end[0] - head_len * math.cos(angle + head_angle), end[1] - head_len * math.sin(angle + head_angle))
    draw.polygon([end, p1, p2], fill=color, outline=(0, 0, 0), width=5)

# ─── MASTER THUMBNAIL BUILDER ────────────────────────────────────────────────

def build_v5_master_thumbnail(config: dict):
    cid = config["id"]
    game_path = config["game_bg"]
    face_path = config["face_crop"]
    out_path  = config["out_thumb"]

    # 1. Base Gameplay Canvas (1080x1920 full bleed)
    game_cv = cv2.imread(str(game_path))
    bg = cv2.resize(game_cv, (CW, CH), interpolation=cv2.INTER_CUBIC)

    # Color boost
    hsv = cv2.cvtColor(bg, cv2.COLOR_BGR2HSV).astype(np.float32)
    hsv[:, :, 1] = np.clip(hsv[:, :, 1] * 1.45, 0, 255)
    hsv[:, :, 2] = np.clip(hsv[:, :, 2] * 1.15, 0, 255)
    bg = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR)

    bg_pil = Image.fromarray(cv2.cvtColor(bg, cv2.COLOR_BGR2RGB))
    bg_pil = ImageEnhance.Contrast(bg_pil).enhance(1.25)
    bg_pil = ImageEnhance.Sharpness(bg_pil).enhance(1.3)

    # 2. Lighting Overlays
    if config.get("police_sirens"):
        siren = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
        sdraw = ImageDraw.Draw(siren)
        for x in range(380):
            a = int(140 * (1 - x / 380) ** 1.4)
            sdraw.line([(x, 0), (x, CH)], fill=(255, 20, 20, a))
        for x in range(380):
            a = int(140 * (1 - x / 380) ** 1.4)
            sdraw.line([(CW - 1 - x, 0), (CW - 1 - x, CH)], fill=(0, 140, 255, a))
        bg_pil.paste(siren, (0, 0), siren)

    if config.get("fire_glow"):
        fire = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
        fdraw = ImageDraw.Draw(fire)
        for y in range(CH - 400, CH):
            prog = (y - (CH - 400)) / 400
            a = int(130 * prog)
            fdraw.line([(0, y), (CW, y)], fill=(255, 80, 10, a))
        bg_pil.paste(fire, (0, 0), fire)

    # 3. Vignette & Bottom Text Darkening Gradient
    grad = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(grad)
    grad_start = int(CH * 0.45)
    for y in range(grad_start, CH):
        prog = (y - grad_start) / (CH - grad_start)
        a = int(245 * (prog ** 1.2))
        gdraw.line([(0, y), (CW, y)], fill=(0, 0, 0, min(a, 245)))
    for y in range(250):
        a = int(160 * (1 - y / 250) ** 2)
        gdraw.line([(0, y), (CW, y)], fill=(0, 0, 0, a))
    bg_pil.paste(grad, (0, 0), grad)

    # 4. Kai Reactor Badge
    badge_img = build_kai_reactor_badge(face_path, size=config.get("badge_size", 460), rim_color=config.get("rim_color", (255, 220, 0)))
    badge_w, badge_h = badge_img.size
    bx = (CW - badge_w) // 2
    by = config.get("badge_y", 80)
    bg_pil.paste(badge_img, (bx, by), badge_img)

    # 5. Build Tilted Graphic & Text Layer
    banner_layer = Image.new("RGBA", (CW, 950), (0, 0, 0, 0))
    bdraw = ImageDraw.Draw(banner_layer)

    f_hook  = ImageFont.truetype("C:/Windows/Fonts/impact.ttf", config.get("hook_size", 140))
    f_sub   = ImageFont.truetype("C:/Windows/Fonts/impact.ttf", config.get("sub_size", 62))
    f_badge = ImageFont.truetype("C:/Windows/Fonts/ariblk.ttf", 38)

    # Badge Pill
    b_text = config["badge"]
    dt = ImageDraw.Draw(banner_layer)
    bbox = dt.textbbox((0, 0), b_text, font=f_badge)
    pbw = (bbox[2] - bbox[0]) + 52
    pbh = (bbox[3] - bbox[1]) + 24
    pbx = (CW - pbw) // 2
    pby = 20
    badge_bg = config.get("badge_bg", (220, 20, 20))
    badge_fg = config.get("badge_fg", (255, 255, 255))
    bdraw.rounded_rectangle([(pbx, pby), (pbx + pbw, pby + pbh)], radius=12, fill=badge_bg, outline=(255, 255, 255), width=3)
    bdraw.text((CW // 2, pby + pbh // 2), b_text, font=f_badge, fill=badge_fg, anchor="mm")

    # 5 Gold Stars (if enabled)
    curr_y = pby + pbh + 45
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
        curr_y += 140
        draw_3d_text(bdraw, CW // 2, curr_y, config["hook2"], f_hook,
                     fill_color=config.get("hook2_color", (255, 255, 255)), stroke_w=18, shadow_depth=14)

    # Sub-hook in Pill Banner
    curr_y += 120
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
    canvas_y = config.get("banner_y", 920)
    bg_pil.paste(banner_rot, (0, canvas_y), banner_rot)

    # Curiosity Arrow
    if config.get("draw_arrow"):
        arrow_layer = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
        adraw = ImageDraw.Draw(arrow_layer)
        draw_curved_arrow(adraw, config["arrow_start"], config["arrow_end"], config["arrow_control"])
        bg_pil.paste(arrow_layer, (0, 0), arrow_layer)

    # Save final master thumbnail
    bg_pil.save(out_path, quality=97)
    print(f"  ✓ V5 MASTER THUMBNAIL SAVED: {out_path.name}")

# ─── CONFIGURATIONS ──────────────────────────────────────────────────────────

CONFIGS = [
    {
        "id": "c1",
        "game_bg": SCRATCH_DIR / "game_c1_20s.jpg", # Gas station chase background
        "face_crop": SCRATCH_DIR / "kai_c1_35s.jpg", # Shocked reaction face
        "out_thumb": THUMB_DIR / "v3_kai_day1_c1_thumb.jpg",
        "police_sirens": True,
        "draw_stars": True,
        "badge": "5-STAR POLICE CHASE",
        "badge_bg": (220, 20, 20),
        "badge_fg": (255, 255, 255),
        "hook1": "5-STAR",
        "hook1_color": (255, 230, 0),
        "hook2": "WANTED?!",
        "hook2_color": (255, 255, 255),
        "sub_hook": "KAI FALLS OUT HIS CHAIR!",
        "sub_bg": (255, 215, 0),
        "sub_fg": (0, 0, 0),
        "banner_y": 920,
        "badge_y": 80,
        "rim_color": (255, 220, 0),
    },
    {
        "id": "c2",
        "game_bg": SCRATCH_DIR / "game_c2_clean_27s.jpg", # Clean close-up of masked psycho grabbing Lucia! Zero subs!
        "face_crop": SCRATCH_DIR / "kai_c2_15s.jpg",
        "out_thumb": THUMB_DIR / "v3_kai_day1_c2_thumb.jpg",
        "fire_glow": True,
        "badge": "VICE CITY PSYCHO",
        "badge_bg": (220, 20, 20),
        "badge_fg": (255, 255, 255),
        "hook1": "WEIRDEST NPC",
        "hook1_color": (255, 230, 0),
        "hook2": "EVER?!",
        "hook2_color": (255, 255, 255),
        "sub_hook": "VICE CITY IS COOKED!",
        "sub_bg": (255, 215, 0),
        "sub_fg": (0, 0, 0),
        "banner_y": 940,
        "badge_y": 80,
        "rim_color": (255, 50, 50),
    },
    {
        "id": "c3",
        "game_bg": SCRATCH_DIR / "game_c3_20s.jpg", # Lucia on red quad bike outside truck
        "face_crop": SCRATCH_DIR / "kai_c3_50s.jpg", # Kai stunned face
        "out_thumb": THUMB_DIR / "v3_kai_day1_c3_thumb.jpg",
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
        "banner_y": 940,
        "badge_y": 80,
        "rim_color": (255, 220, 0),
    },
]

def main():
    print("=" * 70)
    print("  GENERATING V5 MASTER NEXT-LEVEL THUMBNAILS FOR KAI CENAT CLIPS")
    print("=" * 70)
    for cfg in CONFIGS:
        print(f"\nProcessing {cfg['id'].upper()}...")
        build_v5_master_thumbnail(cfg)
    print("\n" + "=" * 70)
    print("  ALL 3 V5 MASTER THUMBNAILS COMPLETED!")
    print("=" * 70)

if __name__ == "__main__":
    main()
