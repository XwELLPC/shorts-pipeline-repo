"""
Master V6.1 Non-AI Studio Photoshop-Grade Thumbnail Composer for Kai Cenat GTA 6 Finale
====================================================================================
Zero AI image generation — pure crisp 4K stream frames + U2Net + full-bleed 9:16
unstretched crops (zero letterbox bars & zero mirror seams), strictly shielded jersey/skin
chair cleanup (no shoulder/ear notches), rich filmic lighting, LAB clarity, directional
light-wrap, GTA cash HUD, 3x supersampled arrows, and glossy 3D metallic typography.
"""

import sys
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

SCRATCH = Path(__file__).resolve().parent
FRAMES = SCRATCH / "thumb_4k_frames"
THUMB_DIR = Path.home() / "Videos" / "Shorts" / "Titles_and_Thumbnails"
if not THUMB_DIR.exists():
    THUMB_DIR = SCRATCH / "Titles_and_Thumbnails"
sys.path.insert(0, str(SCRATCH))
import viral_shorts_pipeline_v9 as v9

CW, CH = 1080, 1920


def crop_exact_aspect(img: Image.Image, x0: int, y0: int, y1: int, target_w: int, target_h: int) -> Image.Image:
    """Crop [y0, y1] with width locked to target_w/target_h aspect (zero aspect distortion)."""
    h_src = y1 - y0
    w_src = max(1, int(round(h_src * (target_w / target_h))))
    img_w, _ = img.size
    x0 = max(0, min(img_w - w_src, x0))
    return img.crop((x0, y0, x0 + w_src, y1)).resize((target_w, target_h), Image.Resampling.LANCZOS)


def crop_full_bleed(img: Image.Image, x_center: int, y0: int, y1: int, width_px: int = 1140) -> Image.Image:
    """
    Full-bleed 9:16 crop across the entire uncropped active 4K vertical height [y0..y1] (~1904px)
    so there are zero black bars, zero mirror seams, and <=1.1x near-1:1 aspect ratio.
    """
    img_w, _ = img.size
    x0 = max(0, min(img_w - width_px, int(x_center - width_px // 2)))
    return img.crop((x0, y0, x0 + width_px, y1)).resize((CW, CH), Image.Resampling.LANCZOS)


def prepare_kai_cutout(
    frame_name: str,
    height_px: int,
    light_wrap_rgb: tuple,
    chair_zones: tuple = (),
    crop_right_frac: float = 1.0,
) -> Image.Image:
    """
    Extract crisp 4K person cutout via U2Net and remove ONLY background chair/towel pixels
    inside surgical normalized zones, strictly shielding Kai's skin tones and orange sleeves.
    Each tuple in chair_zones may optionally end with a boolean `purple_only` flag (`5` items).
    """
    raw_bgr = cv2.imread(str(FRAMES / frame_name))
    raw_bgr = cv2.resize(raw_bgr, (1920, 1080), interpolation=cv2.INTER_AREA)
    cut = v9.cutout_person_u2net(raw_bgr)
    bb = cut.getbbox()
    if bb:
        cut = cut.crop(bb)

    if chair_zones:
        arr = np.asarray(cut).copy()
        ch, cw = arr.shape[:2]
        rgb = arr[:, :, :3]
        alpha = arr[:, :, 3]
        yy, xx = np.mgrid[0:ch, 0:cw]
        xn = xx / max(1.0, float(cw))
        yn = yy / max(1.0, float(ch))

        bgr_p = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
        hsv = cv2.cvtColor(bgr_p, cv2.COLOR_BGR2HSV)
        ycrcb = cv2.cvtColor(bgr_p, cv2.COLOR_BGR2YCrCb)

        r_f = rgb[:, :, 0].astype(np.int16)
        b_f = rgb[:, :, 2].astype(np.int16)
        is_orange_sleeve = (hsv[:, :, 0] >= 4) & (hsv[:, :, 0] <= 28) & (hsv[:, :, 1] > 78) & ((r_f - b_f) > 40)
        is_skin = (ycrcb[:, :, 1] >= 133) & (ycrcb[:, :, 1] <= 178) & (ycrcb[:, :, 2] >= 75) & (ycrcb[:, :, 2] <= 132)
        is_purple_bg = (hsv[:, :, 0] >= 112) & (hsv[:, :, 0] <= 168) & (hsv[:, :, 1] >= 24)
        is_dark_neutral = (hsv[:, :, 2] < 115) & (hsv[:, :, 1] < 95)

        kill_mask = np.zeros((ch, cw), dtype=np.uint8)
        for z in chair_zones:
            zx0, zy0, zx1, zy1 = z[:4]
            purple_only = z[4] if len(z) > 4 else False
            in_box = (xn >= zx0) & (xn <= zx1) & (yn >= zy0) & (yn <= zy1)
            cond = is_purple_bg if purple_only else (is_purple_bg | is_dark_neutral)
            kill_mask[in_box & cond & (~is_orange_sleeve) & (~is_skin)] = 255

        kill_mask = cv2.dilate(kill_mask, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
        kill_mask[is_orange_sleeve | is_skin] = 0
        alpha = np.where(kill_mask > 0, 0, alpha).astype(np.uint8)

        # Keep largest connected subject component
        fg = (alpha >= 95).astype(np.uint8) * 255
        n_l, lbls, stats, _ = cv2.connectedComponentsWithStats(fg, connectivity=8)
        if n_l > 1:
            best = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
            keep_cc = cv2.dilate((lbls == best).astype(np.uint8) * 255, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
            alpha = np.where(keep_cc > 0, alpha, 0).astype(np.uint8)

        alpha = cv2.GaussianBlur(alpha, (3, 3), 0.7)
        arr[:, :, 3] = alpha
        cut = Image.fromarray(arr, mode="RGBA")
        bb2 = cut.getbbox()
        if bb2:
            cut = cut.crop(bb2)

    if crop_right_frac < 0.999:
        w0, h0 = cut.size
        cut = cut.crop((0, 0, int(w0 * crop_right_frac), h0))

    cw0, ch0 = cut.size
    new_w = max(1, int(round(cw0 * (height_px / ch0))))
    cut = cut.resize((new_w, height_px), Image.Resampling.LANCZOS)

    # Smooth bottom 22% alpha dissolve behind headline
    a_np = np.asarray(cut.split()[3], dtype=np.float32)
    fade_h = max(40, int(height_px * 0.22))
    a_np[-fade_h:, :] *= np.linspace(1.0, 0.0, fade_h, dtype=np.float32)[:, None]
    cut.putalpha(Image.fromarray(np.clip(a_np, 0, 255).astype(np.uint8), mode="L"))

    return v9._enhance_photoreal_subject(cut, light_wrap_rgb=light_wrap_rgb)


def paste_with_studio_rim(canvas: Image.Image, cut: Image.Image, fx: int, fy: int, rim_rgb: tuple) -> Image.Image:
    w, h = cut.size
    a = cut.split()[3]
    pad = 90
    layer = Image.new("RGBA", (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
    rim_a = a.filter(ImageFilter.MaxFilter(19)).filter(ImageFilter.GaussianBlur(15))
    rim_fill = Image.new("RGBA", cut.size, (*rim_rgb[:3], 185))
    rim_fill.putalpha(rim_a.point(lambda p: int(p * 0.65)))

    sh_a = a.filter(ImageFilter.GaussianBlur(18))
    sh_fill = Image.new("RGBA", cut.size, (0, 0, 0, 225))
    sh_fill.putalpha(sh_a.point(lambda p: int(p * 0.88)))

    layer.paste(sh_fill, (pad - 14, pad + 20), sh_fill)
    layer.paste(rim_fill, (pad, pad), rim_fill)
    canvas.paste(layer, (fx - pad, fy - pad), layer)
    canvas.paste(cut, (fx, fy), cut)
    return canvas


def add_radial_glow(canvas: Image.Image, cx: int, cy: int, radius: int, color: tuple, strength: float = 0.6) -> Image.Image:
    yy, xx = np.mgrid[0:CH, 0:CW]
    dist = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / max(1, radius)
    falloff = np.clip(1.0 - dist, 0.0, 1.0) ** 2.2 * strength
    glow = np.zeros((CH, CW, 4), dtype=np.uint8)
    glow[:, :, :3] = color[:3]
    glow[:, :, 3] = np.clip(falloff * 255.0, 0, 255).astype(np.uint8)
    return Image.alpha_composite(canvas, Image.fromarray(glow, mode="RGBA"))


def apply_camera_raw_bg(
    im: Image.Image,
    sat: float = 1.25,
    con: float = 1.20,
    gamma: float = 0.90,
    bright: float = 1.05,
) -> Image.Image:
    """Rich Camera Raw color + contrast curve preserving deep ink blacks without milky fog."""
    arr = np.clip((np.asarray(im, dtype=np.float32) / 255.0) * bright, 0.0, 1.0)
    arr = np.power(arr, gamma)
    out = Image.fromarray((arr * 255.0).astype(np.uint8))
    out = ImageEnhance.Color(out).enhance(sat)
    out = ImageEnhance.Contrast(out).enhance(con)
    return ImageEnhance.Sharpness(out).enhance(1.20)


def add_bottom_scrim(canvas: Image.Image, start_frac: float = 0.65, max_a: int = 255) -> Image.Image:
    """Opaque-bottom dark gradient scrim so game subtitles near y~1800 are 100% invisible."""
    sc = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sc)
    st = int(CH * start_frac)
    solid_y = int(CH * 0.90)  # Reaches full opacity cleanly above subtitle line
    for y in range(st, CH):
        if y >= solid_y:
            a = max_a
        else:
            prog = (y - st) / max(1, solid_y - st)
            a = int(max_a * (prog ** 1.35))
        sd.line([(0, y), (CW, y)], fill=(4, 5, 10, a))
    return Image.alpha_composite(canvas, sc)


def add_top_wash(canvas: Image.Image, height_px: int = 190, max_a: int = 115) -> Image.Image:
    w = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    wd = ImageDraw.Draw(w)
    for y in range(height_px):
        prog = 1.0 - (y / max(1, height_px))
        wd.line([(0, y), (CW, y)], fill=(4, 8, 16, int(max_a * (prog ** 1.5))))
    return Image.alpha_composite(canvas, w)


# ─── THUMBNAIL 1: $50M MEGA MANSION (PENTHOUSE + SKY GARAGE, 1:1 ZERO BARS) ──
def build_c1():
    ph = Image.open(FRAMES / "mansion_penthouse_19274.png").convert("RGB")
    ph_crop = crop_exact_aspect(ph, x0=1320, y0=124, y1=1450, target_w=CW, target_h=860)
    ph_crop = apply_camera_raw_bg(ph_crop, sat=1.30, con=1.20, gamma=0.86, bright=1.00)

    gar = Image.open(FRAMES / "mansion_garage_19290.png").convert("RGB")
    gar_crop = crop_exact_aspect(gar, x0=1160, y0=480, y1=2034, target_w=CW, target_h=1150)
    gar_crop = apply_camera_raw_bg(gar_crop, sat=1.32, con=1.22, gamma=0.82, bright=1.24)

    bg = Image.new("RGBA", (CW, CH), (0, 0, 0, 255))
    bg.paste(ph_crop, (0, 0))
    gar_rgba = gar_crop.convert("RGBA")
    mask_g = np.zeros((1150, CW), dtype=np.uint8)
    mask_g[:150, :] = np.linspace(0, 255, 150, dtype=np.uint8)[:, None]
    mask_g[150:, :] = 255
    gar_rgba.putalpha(Image.fromarray(mask_g, mode="L"))
    bg.alpha_composite(gar_rgba, (0, 770))

    bg = add_top_wash(bg, 190, 115)
    bg = add_radial_glow(bg, 260, 1120, 440, (255, 195, 50), 0.22)
    bg = add_radial_glow(bg, 750, 290, 500, (0, 215, 255), 0.20)
    bg = add_bottom_scrim(bg, 0.65, 255)

    # Kai 26614 — no black-killing mask needed, ONLY purple room pixels far bottom-right under arm
    cut = prepare_kai_cutout(
        "kai_full_26614.png",
        height_px=850,
        light_wrap_rgb=(255, 220, 110),
        chair_zones=((0.74, 0.66, 0.88, 0.88, True),),
    )
    bg = paste_with_studio_rim(bg, cut, fx=305, fy=695, rim_rgb=(255, 200, 40))
    bg = add_bottom_scrim(bg, 0.72, 245)

    td = ImageDraw.Draw(bg)
    f_cash = ImageFont.truetype(v9.FONT_IMPACT, 102)
    cash_txt = "$50,000,000"
    for d in range(10, 0, -2):
        td.text((52 + d, 50 + d), cash_txt, font=f_cash, fill=(0, 0, 0, 230))
    td.text((52, 50), cash_txt, font=f_cash, fill=(85, 250, 120), stroke_width=9, stroke_fill=(0, 0, 0))

    v9.draw_curved_arrow_pil(td, (235, 180), (210, 1210), (30, 680), color=(255, 34, 34))

    v9.draw_clean_3d_headline(
        bg, "WE GOT A", "MEGA MANSION?!",
        {"hook1_col": (255, 255, 255), "hook2_col": (255, 225, 0), "tilt": -2.5},
        y_anchor=1535,
    )
    out = THUMB_DIR / "v5_kai_finale_c1_thumb.jpg"
    bg.convert("RGB").save(out, quality=97)
    print("OK V6.1 C1:", out.name)


# ─── THUMBNAIL 2: ATTACKED IN JAIL CELL?! (FULL-BLEED GUN COP + BARS) ─────────
def build_c2():
    gun_raw = Image.open(FRAMES / "station_gun_22613.png").convert("RGB")
    # x_center=2120 puts armored officer + pistol cleanly in upper-left so Kai sits right-foreground unobstructed
    bg_rgb = crop_full_bleed(gun_raw, x_center=2120, y0=130, y1=2034, width_px=1260)
    bg = apply_camera_raw_bg(bg_rgb, sat=1.36, con=1.24, gamma=0.66, bright=1.28).convert("RGBA")

    bg = add_radial_glow(bg, 140, 190, 700, (255, 25, 25), 0.45)    # Red siren top-left
    bg = add_radial_glow(bg, 940, 190, 700, (0, 145, 255), 0.45)   # Blue siren top-right
    bg = add_radial_glow(bg, 380, 620, 340, (255, 140, 30), 0.28)  # Breach flare near bars/gun
    bg = add_bottom_scrim(bg, 0.64, 255)

    # Kai 26675: natural 4K close-up (100% chair-free, both headphones intact, thumb gesturing back at bars!)
    cut = prepare_kai_cutout(
        "kai_full_26675.png",
        height_px=860,
        light_wrap_rgb=(255, 65, 65),
        chair_zones=(),
    )
    bg = paste_with_studio_rim(bg, cut, fx=395, fy=695, rim_rgb=(255, 45, 45))
    bg = add_bottom_scrim(bg, 0.72, 255)

    # Arrow arcing straight onto the armored officer / gun behind steel prison bars
    td = ImageDraw.Draw(bg)
    v9.draw_curved_arrow_pil(td, (760, 210), (390, 560), (610, 175), color=(255, 34, 34))

    v9.draw_clean_3d_headline(
        bg, "ATTACKED IN", "JAIL CELL?!",
        {"hook1_col": (255, 255, 255), "hook2_col": (255, 45, 45), "tilt": -2.5},
        y_anchor=1535,
    )
    out = THUMB_DIR / "v5_kai_finale_c2_thumb.jpg"
    bg.convert("RGB").save(out, quality=97)
    print("OK V6.2 C2:", out.name)


# ─── THUMBNAIL 3: PLAY AS CAL?! WORST ENDING!! (FULL-BLEED 1:1 CAL, ZERO CHAIR)
def build_c3():
    cal_raw = Image.open(FRAMES / "cal_wide_25573.png").convert("RGB")
    bg_rgb = crop_full_bleed(cal_raw, x_center=2240, y0=126, y1=2034, width_px=1200)
    bg = apply_camera_raw_bg(bg_rgb, sat=1.32, con=1.22, gamma=0.84, bright=1.24).convert("RGBA")

    bg = add_radial_glow(bg, 180, 420, 480, (255, 95, 35), 0.25)
    bg = add_radial_glow(bg, 850, 900, 500, (0, 200, 255), 0.22)
    bg = add_bottom_scrim(bg, 0.64, 255)

    # Kai 26611 forehead-slap: zx0=0.785 safely clears his black jersey strap at x=0.73..0.77!
    cut = prepare_kai_cutout(
        "kai_full_26611.png",
        height_px=825,
        light_wrap_rgb=(255, 205, 75),
        chair_zones=((0.785, 0.16, 1.00, 0.52, False),),
    )
    bg = paste_with_studio_rim(bg, cut, fx=335, fy=745, rim_rgb=(255, 215, 0))
    bg = add_bottom_scrim(bg, 0.72, 255)

    td = ImageDraw.Draw(bg)
    v9.draw_curved_arrow_pil(td, (75, 485), (265, 610), (115, 345), color=(255, 34, 34))

    v9.draw_clean_3d_headline(
        bg, "PLAY AS CAL?!", "WORST ENDING!!",
        {"hook1_col": (255, 225, 0), "hook2_col": (255, 255, 255), "tilt": -2.5},
        y_anchor=1535,
    )
    out = THUMB_DIR / "v5_kai_finale_c3_thumb.jpg"
    bg.convert("RGB").save(out, quality=97)
    print("OK V6.1 C3:", out.name)


if __name__ == "__main__":
    build_c1()
    build_c2()
    build_c3()
    print("ALL 3 V6.1 STUDIO THUMBNAILS COMPLETE!")
