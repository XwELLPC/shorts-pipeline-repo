"""
V7 Modern Creator Thumbnail Compositor — Zero AI, Zero Clutter, Authentic YouTube Style
======================================================================================
Modelled cleanly on top-performing gaming/streamer thumbnails (dSDUAAr-w_g, VZqAPdUvqnQ, ETWvry6twFA):
  - Full-bleed 4K game photography edge-to-edge (no black void at bottom)
  - Huge flush-anchored close-up creator headshot/chest (no floating waist fade, no neon halo ring)
  - Clean straight top-left bold display typography + authentic minimal GTA HUD ($50M / 5 Wanted Stars)
  - Zero cartoon dashed red arrows or crooked 2-line bottom gradient blocks.
"""

import sys
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageEnhance, ImageFilter

SCRATCH = Path(__file__).resolve().parent
SHORTS_DIR = Path.home() / "Videos" / "Shorts"
TSRC = SHORTS_DIR / "work_v6_edited" / "thumb_src"
THUMB_DIR = SHORTS_DIR / "Titles_and_Thumbnails"
if not THUMB_DIR.exists():
    THUMB_DIR = SCRATCH / "Titles_and_Thumbnails"
sys.path.insert(0, str(SCRATCH))
import viral_shorts_pipeline_v9 as v9

CW, CH = 1080, 1920


def crop_exact(im: Image.Image, x0: int, y0: int, y1: int, tw: int, th: int) -> Image.Image:
    h_s = y1 - y0
    w_s = max(1, int(round(h_s * (tw / th))))
    iw, _ = im.size
    x0 = max(0, min(iw - w_s, x0))
    return im.crop((x0, y0, x0 + w_s, y1)).resize((tw, th), Image.Resampling.LANCZOS)


def crop_full(im: Image.Image, x_center: int, y0: int, y1: int, width_px: int = 1220) -> Image.Image:
    iw, _ = im.size
    x0 = max(0, min(iw - width_px, int(x_center - width_px // 2)))
    return im.crop((x0, y0, x0 + width_px, y1)).resize((CW, CH), Image.Resampling.LANCZOS)


def grade_scene(im: Image.Image, sat: float = 1.24, con: float = 1.18, gamma: float = 0.88, bright: float = 1.08) -> Image.Image:
    arr = np.clip((np.asarray(im, dtype=np.float32) / 255.0) * bright, 0.0, 1.0)
    arr = np.power(arr, gamma)
    out = Image.fromarray((arr * 255.0).astype(np.uint8))
    out = ImageEnhance.Color(out).enhance(sat)
    out = ImageEnhance.Contrast(out).enhance(con)
    return ImageEnhance.Sharpness(out).enhance(1.18)


def extract_tight_face(
    png_name: str,
    target_h: int = 920,
    tight_box_frac: tuple = (0.0, 0.0, 1.0, 1.0),
    chair_right_clean: bool = False,
) -> Image.Image:
    """
    Extract crisp 4K person cutout (solid interior #3 hole-filled), crop tightly onto
    head + upper shoulders so it anchors flush into the bottom-right corner with ZERO
    floating blurry waist and ZERO cartoon neon outline halo.
    """
    bgr = cv2.imread(str(TSRC / png_name))
    bgr = cv2.resize(bgr, (1920, 1080), interpolation=cv2.INTER_AREA)
    cut = v9.cutout_person_u2net(bgr)
    bb = cut.getbbox()
    if bb:
        cut = cut.crop(bb)

    if chair_right_clean:
        # Cleanly suppress chair bolster peeking behind right ear/neck in forehead-slap frame (protected skin/orange)
        arr = np.asarray(cut).copy()
        ch, cw = arr.shape[:2]
        rgb = arr[:, :, :3]
        alpha = arr[:, :, 3]
        yy, xx = np.mgrid[0:ch, 0:cw]
        xn, yn = xx / max(1.0, float(cw)), yy / max(1.0, float(ch))
        bgr_p = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
        hsv = cv2.cvtColor(bgr_p, cv2.COLOR_BGR2HSV)
        ycrcb = cv2.cvtColor(bgr_p, cv2.COLOR_BGR2YCrCb)
        r_f, b_f = rgb[:, :, 0].astype(np.int16), rgb[:, :, 2].astype(np.int16)
        is_orange = (hsv[:, :, 0] >= 4) & (hsv[:, :, 0] <= 28) & (hsv[:, :, 1] > 78) & ((r_f - b_f) > 40)
        is_skin = (ycrcb[:, :, 1] >= 133) & (ycrcb[:, :, 1] <= 178) & (ycrcb[:, :, 2] >= 75) & (ycrcb[:, :, 2] <= 132)
        in_bolster = (xn >= 0.775) & (yn >= 0.16) & (yn <= 0.64)
        alpha = np.where(in_bolster & (~is_orange) & (~is_skin), 0, alpha).astype(np.uint8)
        arr[:, :, 3] = cv2.GaussianBlur(alpha, (3, 3), 0.6)
        cut = Image.fromarray(arr, mode="RGBA")
        bb2 = cut.getbbox()
        if bb2:
            cut = cut.crop(bb2)

    # Apply tight chest-up closeup framing before scaling (keep full left arm natural edge!)
    w0, h0 = cut.size
    x0, y0, x1, y1 = tight_box_frac
    cut = cut.crop((int(w0 * x0), int(h0 * y0), int(w0 * x1), int(h0 * y1)))

    cw0, ch0 = cut.size
    new_w = max(1, int(round(cw0 * (target_h / ch0))))
    cut = cut.resize((new_w, target_h), Image.Resampling.LANCZOS)

    # Clean natural Camera Raw skin contrast & purple room bounce cleanup WITHOUT colored sticker wrap
    return v9._enhance_photoreal_subject(cut, light_wrap_rgb=None)


# ─── C1: $50,000,000 MEGA MANSION ──────────────────────────────────────────────
def build_c1():
    ph = Image.open(TSRC / "c1_penthouse.png").convert("RGB")
    ph_crop = crop_exact(ph, x0=1320, y0=124, y1=1460, tw=CW, th=940)
    ph_crop = grade_scene(ph_crop, sat=1.28, con=1.18, gamma=0.88, bright=1.00)

    gar = Image.open(TSRC / "c1_garage.png").convert("RGB")
    gar_crop = crop_exact(gar, x0=1140, y0=460, y1=2034, tw=CW, th=1150)
    gar_crop = grade_scene(gar_crop, sat=1.28, con=1.20, gamma=0.84, bright=1.22)

    bg = Image.new("RGBA", (CW, CH), (0, 0, 0, 255))
    bg.paste(ph_crop, (0, 0))
    gar_rgba = gar_crop.convert("RGBA")
    mask_g = np.zeros((1150, CW), dtype=np.uint8)
    mask_g[:140, :] = np.linspace(0, 255, 140, dtype=np.uint8)[:, None]
    mask_g[140:, :] = 255
    gar_rgba.putalpha(Image.fromarray(mask_g, mode="L"))
    bg.alpha_composite(gar_rgba, (0, 770))

    # Full un-sliced arm bottom-right flush (`no straight vertical left crop seam!`)
    kai_cut = extract_tight_face("c1_kai.png", target_h=910, tight_box_frac=(0.0, 0.0, 1.0, 0.90))
    v9.generate_modern_creator_thumbnail(
        bg.convert("RGB"),
        THUMB_DIR / "v5_kai_finale_c1_thumb.jpg",
        face_cutout_rgba=kai_cut,
        face_anchor_right_bot=(CW + 95, CH),
        top_headline="MEGA MANSION",
        sub_hud_text="$50,000,000",
        sub_hud_color=(82, 248, 120),
    )


# ─── C2: JAIL CELL BREACH ──────────────────────────────────────────────────────
def build_c2():
    gun = Image.open(TSRC / "c2_gun_bars.png").convert("RGB")
    bg_rgb = crop_full(gun, x_center=2120, y0=130, y1=1960, width_px=1200)
    bg_rgb = grade_scene(bg_rgb, sat=1.30, con=1.22, gamma=0.66, bright=1.28)
    bg = bg_rgb.convert("RGBA")

    yy, xx = np.mgrid[0:CH, 0:CW]
    for cx, cy, rad, col, st in [(140, 220, 680, (255, 35, 35), 0.34), (940, 220, 680, (0, 145, 255), 0.34)]:
        dist = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / rad
        fall = (np.clip(1.0 - dist, 0.0, 1.0) ** 2.2) * st
        gl = np.zeros((CH, CW, 4), dtype=np.uint8)
        gl[:, :, :3] = col
        gl[:, :, 3] = np.clip(fall * 255, 0, 255).astype(np.uint8)
        bg = Image.alpha_composite(bg, Image.fromarray(gl, mode="RGBA"))

    # Keep full natural orange sleeve silhouette, clean flush right-bottom anchor
    kai_cut = extract_tight_face("c2_kai_intense.png", target_h=940, tight_box_frac=(0.0, 0.0, 1.0, 0.92))
    v9.generate_modern_creator_thumbnail(
        bg.convert("RGB"),
        THUMB_DIR / "v5_kai_finale_c2_thumb.jpg",
        face_cutout_rgba=kai_cut,
        face_anchor_right_bot=(CW + 115, CH),
        top_headline="JAIL ATTACK",
        wanted_stars=5,
    )


# ─── C3: PLAY AS CAL?! WORST ENDING ────────────────────────────────────────────
def build_c3():
    cal = Image.open(TSRC / "c3_cal.png").convert("RGB")
    # Crop y1=1660 strictly above brown desk/laptop ledge so floral shirt fills bottom-left seamlessly!
    bg_rgb = crop_full(cal, x_center=2160, y0=126, y1=1660, width_px=960)
    bg_rgb = grade_scene(bg_rgb, sat=1.28, con=1.20, gamma=0.84, bright=1.22)

    kai_cut = extract_tight_face("c3_kai_slap.png", target_h=930, tight_box_frac=(0.0, 0.0, 0.96, 0.94), chair_right_clean=True)
    v9.generate_modern_creator_thumbnail(
        bg_rgb,
        THUMB_DIR / "v5_kai_finale_c3_thumb.jpg",
        face_cutout_rgba=kai_cut,
        face_anchor_right_bot=(CW + 40, CH),
        top_headline="WORST ENDING",
    )


if __name__ == "__main__":
    build_c1()
    build_c2()
    build_c3()
    print("ALL 3 V7 MODERN CREATOR THUMBNAILS COMPLETE!")
