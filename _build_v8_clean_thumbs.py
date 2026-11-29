"""
V8 Clean Real-Frame Creator Thumbnails (Thumbnails 14 & 15 ONLY; Short 13 untouched)
=================================================================================
Modelled cleanly on real high-performing Shorts reaction thumbnails (FxQ6SWFp2zo DNA):
  - ZERO pasted U2Net cutout stickers, ZERO fuzzy hair edges, ZERO cartoon arrows
  - Top panel (0..780): Ultra-sharp 4K Kai expression tightly framed free of chat/tickers
  - Crisp 4px white divider seam + sleek legible center hook caption (matching the new subtitles!)
  - Bottom panel (784..1920): Full uncropped high-clarity 4K gameplay peak moment
"""

import math
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

SHORTS_DIR = Path.home() / "Videos" / "Shorts"
TF = SHORTS_DIR / "work_v11" / "tframes"
THUMB_DIR = Path(__file__).resolve().parent / "Titles_and_Thumbnails"
if (SHORTS_DIR / "Titles_and_Thumbnails").exists():
    THUMB_DIR = SHORTS_DIR / "Titles_and_Thumbnails"
FONT_ARIBLK = "C:/Windows/Fonts/ariblk.ttf"
FONT_IMPACT = "C:/Windows/Fonts/impact.ttf"
CW, CH = 1080, 1920


def enhance_real_4k_crop(im: Image.Image, target_w: int, target_h: int, gamma: float = 0.90, sat: float = 1.24, con: float = 1.16, cool_purple: bool = False) -> Image.Image:
    """Resize 4K crop via Lanczos, apply balanced filmic gamma + subtle LAB clarity + unsharp."""
    im = im.resize((target_w, target_h), Image.Resampling.LANCZOS)
    arr = np.asarray(im, dtype=np.float32) / 255.0
    arr = np.power(np.clip(arr, 0.0, 1.0), gamma)
    rgb = (arr * 255.0).astype(np.uint8)

    if cool_purple:
        # Tone down Kai's harsh bedroom neon magenta wall slightly so face & orange jersey pop naturally
        hsv = cv2.cvtColor(cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR), cv2.COLOR_BGR2HSV).astype(np.float32)
        mag = (hsv[:, :, 0] >= 122) & (hsv[:, :, 0] <= 168) & (hsv[:, :, 1] > 42)
        rf = rgb.astype(np.float32)
        rf[mag, 2] *= 0.84
        rf[mag, 0] *= 0.93
        rgb = np.clip(rf, 0, 255).astype(np.uint8)

    # Gentle LAB CLAHE micro-contrast (sharp real texture without plastic smoothing)
    lab = cv2.cvtColor(cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR), cv2.COLOR_BGR2LAB)
    l_ch, a_ch, b_ch = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=1.5, tileGridSize=(8, 8))
    lab[:, :, 0] = np.clip(0.75 * l_ch + 0.25 * clahe.apply(l_ch), 0, 255).astype(np.uint8)
    out = Image.fromarray(cv2.cvtColor(cv2.cvtColor(lab, cv2.COLOR_LAB2BGR), cv2.COLOR_BGR2RGB))

    out = ImageEnhance.Color(out).enhance(sat)
    out = ImageEnhance.Contrast(out).enhance(con)
    return out.filter(ImageFilter.UnsharpMask(radius=1.3, percent=110, threshold=2))


def crop_aspect_fill(im: Image.Image, x_center: int, y0: int, y1: int, target_w: int, target_h: int) -> Image.Image:
    """Extract clean aspect-locked crop centered at `x_center` over `[y0, y1]` (zero stretching)."""
    iw, _ = im.size
    h_s = y1 - y0
    w_s = max(1, int(round(h_s * (target_w / target_h))))
    x0 = max(0, min(iw - w_s, int(x_center - w_s // 2)))
    return im.crop((x0, y0, x0 + w_s, y1))


def compose_split_thumb(
    top_rgb: Image.Image,
    bot_rgb: Image.Image,
    line1: str,
    line2: str,
    col1: tuple,
    col2: tuple,
    out_path: Path,
    split_y: int = 770,
    wanted_stars: int = 0,
):
    canvas = Image.new("RGBA", (CW, CH), (10, 12, 18, 255))
    canvas.paste(top_rgb.convert("RGBA"), (0, 0))
    canvas.paste(bot_rgb.convert("RGBA"), (0, split_y + 4))

    # Crisp 4px white divider seam (FxQ6SWFp2zo visual signature)
    d = ImageDraw.Draw(canvas)
    d.rectangle([(0, split_y), (CW, split_y + 4)], fill=(255, 255, 255, 250))

    # Gentle local dark shadow band along seam ONLY (`y = split_y - 120 .. split_y + 135`) for razor-sharp hook readability
    band = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    bd = ImageDraw.Draw(band)
    for y in range(split_y - 115, split_y + 145):
        dist = abs(y - (split_y + 2)) / 135.0
        alpha = int(175 * max(0.0, 1.0 - dist) ** 1.35)
        bd.line([(0, y), (CW, y)], fill=(0, 0, 0, alpha))
    canvas = Image.alpha_composite(canvas, band)

    # Re-draw crisp thin white seam highlight gently behind text
    d = ImageDraw.Draw(canvas)
    font_h = FONT_ARIBLK if Path(FONT_ARIBLK).exists() else FONT_IMPACT

    def _fit(txt: str, start_sz: int) -> ImageFont.FreeTypeFont:
        for sz in range(start_sz, 48, -4):
            f = ImageFont.truetype(font_h, sz)
            if d.textbbox((0, 0), txt, font=f)[2] <= CW - 90:
                return f
        return ImageFont.truetype(font_h, 48)

    f1 = _fit(line1.upper(), 76)
    f2 = _fit(line2.upper(), 84) if line2 else f1

    def _draw_bold(cy: int, txt: str, fnt: ImageFont.FreeTypeFont, fill: tuple):
        for sh_off in (7, 4):
            d.text((CW // 2 + sh_off, cy + sh_off), txt, font=fnt, fill=(0, 0, 0, 235), anchor="mm", stroke_width=8, stroke_fill=(0, 0, 0, 235))
        d.text((CW // 2, cy), txt, font=fnt, fill=(*fill[:3], 255), anchor="mm", stroke_width=7, stroke_fill=(0, 0, 0, 255))

    if line2:
        _draw_bold(split_y - 38, line1.upper(), f1, col1)
        _draw_bold(split_y + 46, line2.upper(), f2, col2)
    else:
        _draw_bold(split_y, line1.upper(), f1, col1)

    if wanted_stars > 0:
        # Place clean crisp GTA 5-star badge neatly in top-right of the gameplay frame below seam
        r_out, r_in = 22, 9
        sx_end = CW - 44
        sy_c = split_y + 150
        for s_i in range(wanted_stars):
            cx = sx_end - (wanted_stars - 1 - s_i) * 50
            pts = []
            for p_k in range(10):
                ang = -math.pi / 2 + p_k * math.pi / 5
                rad = r_out if p_k % 2 == 0 else r_in
                pts.append((cx + rad * math.cos(ang), sy_c + rad * math.sin(ang)))
            d.polygon([(px + 3, py + 4) for px, py in pts], fill=(0, 0, 0, 220))
            d.polygon(pts, fill=(255, 255, 255, 255), outline=(0, 0, 0, 255), width=2)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(out_path, quality=97)
    print("Saved V8 Clean Split Thumb:", out_path.name)


def main():
    # ─── THUMBNAIL 14 (C2): Kai intense shock TOP + Bright Flashlight Prison Bars BOTTOM ───
    kai_top_raw = Image.open(TF / "kai_lean_6.png").convert("RGB")
    # Frame afro top (~680) through Vice City chest (~1680) -> whole face sits cleanly ABOVE text seam!
    kai_top_crop = crop_aspect_fill(kai_top_raw, x_center=1740, y0=640, y1=1680, target_w=CW, target_h=770)
    kai_top = enhance_real_4k_crop(kai_top_crop, CW, 770, gamma=0.92, sat=1.18, con=1.14, cool_purple=True)

    jail_raw = Image.open(TF / "c2_flash_12.png").convert("RGB")
    jail_crop = crop_aspect_fill(jail_raw, x_center=1960, y0=140, y1=1860, target_w=CW, target_h=1146)
    jail_bot = enhance_real_4k_crop(jail_crop, CW, 1146, gamma=0.72, sat=1.28, con=1.18, cool_purple=False)

    compose_split_thumb(
        kai_top, jail_bot,
        line1="ATTACKED IN", line2="JAIL CELL?!",
        col1=(255, 255, 255), col2=(255, 62, 62),
        out_path=THUMB_DIR / "v5_kai_finale_c2_thumb.jpg",
        split_y=770, wanted_stars=5,
    )

    # ─── THUMBNAIL 15 (C3): Kai Forehead Slap TOP + Uncovered Stunned Cal BOTTOM ────────────
    slap_raw = Image.open(TF / "kai_slap_15.png").convert("RGB")
    # Frame forehead slap top (~660) through Vice City chest (~1620) -> face & chin sit clearly ABOVE seam!
    slap_crop = crop_aspect_fill(slap_raw, x_center=1740, y0=580, y1=1620, target_w=CW, target_h=770)
    slap_top = enhance_real_4k_crop(slap_crop, CW, 770, gamma=0.92, sat=1.18, con=1.14, cool_purple=True)

    cal_raw = Image.open(TF / "c3_cal_30.png").convert("RGB")
    cal_crop = crop_aspect_fill(cal_raw, x_center=2050, y0=126, y1=1820, target_w=CW, target_h=1146)
    cal_bot = enhance_real_4k_crop(cal_crop, CW, 1146, gamma=0.84, sat=1.26, con=1.16, cool_purple=False)

    compose_split_thumb(
        slap_top, cal_bot,
        line1="I PLAY AS CAL?!", line2="WORST ENDING!!",
        col1=(255, 224, 40), col2=(255, 255, 255),
        out_path=THUMB_DIR / "v5_kai_finale_c3_thumb.jpg",
        split_y=770, wanted_stars=0,
    )


if __name__ == "__main__":
    main()
