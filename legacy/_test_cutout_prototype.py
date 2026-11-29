import cv2
import numpy as np
from pathlib import Path
from PIL import Image, ImageFilter, ImageEnhance

SCRATCH = Path(r"C:\Users\premc\.gemini\antigravity\brain\009f6489-8ee6-4695-973f-0deb4f4ec8a3\scratch")


def _locate_subject_head(img_bgr: np.ndarray) -> tuple[int, int, int, int]:
    """Locate streamer head via YCrCb skin-tone clustering + foreground prior (zero external cascades)."""
    h, w = img_bgr.shape[:2]
    ycrcb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2YCrCb)
    # Robust skin mask (works across lighting & warm/purple studio tint)
    cr, cb = ycrcb[:, :, 1], ycrcb[:, :, 2]
    skin = ((cr >= 134) & (cr <= 185) & (cb >= 75) & (cb <= 135)).astype(np.uint8) * 255
    # Restrict search to center 60% horizontally and upper 75% vertically
    roi = np.zeros_like(skin)
    roi[int(h * 0.12):int(h * 0.78), int(w * 0.22):int(w * 0.78)] = 255
    skin = cv2.bitwise_and(skin, roi)
    skin = cv2.morphologyEx(skin, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    n_lbl, _, stats, _ = cv2.connectedComponentsWithStats(skin, connectivity=8)
    if n_lbl > 1:
        best = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
        area = stats[best, cv2.CC_STAT_AREA]
        if area > (h * w) * 0.008:
            fx, fy, fw, fh = (
                int(stats[best, cv2.CC_STAT_LEFT]),
                int(stats[best, cv2.CC_STAT_TOP]),
                int(stats[best, cv2.CC_STAT_WIDTH]),
                int(stats[best, cv2.CC_STAT_HEIGHT]),
            )
            # Enforce reasonable face box ratio
            fw = max(fw, int(w * 0.14))
            fh = max(fh, int(h * 0.26))
            return fx, fy, fw, fh
    return int(w * 0.39), int(h * 0.26), int(w * 0.22), int(h * 0.36)


def segment_webcam_subject(img_bgr: np.ndarray, bg_median_bgr: np.ndarray = None) -> Image.Image:
    """
    Zero-cost Photoshop-style subject segmentation for webcam frame using:
    1. YCrCb skin-blob face locator to anchor definite-foreground (head + upper torso).
    2. Border & optional temporal median background estimation.
    3. Multi-pass OpenCV GrabCut + guided alpha feathering.
    """
    h, w = img_bgr.shape[:2]
    fx, fy, fw, fh = _locate_subject_head(img_bgr)

    # Initialize GrabCut mask
    mask = np.full((h, w), cv2.GC_PR_BGD, dtype=np.uint8)

    # Definite background: outer margins (left 18%, right 18%, top 15%) away from subject
    cx = fx + fw // 2
    subj_left = max(0, cx - int(fw * 1.45))
    subj_right = min(w, cx + int(fw * 1.45))
    subj_top = max(0, fy - int(fh * 0.55))

    mask[:, :max(1, subj_left - int(w * 0.05))] = cv2.GC_BGD
    mask[:, min(w - 1, subj_right + int(w * 0.05)):] = cv2.GC_BGD
    mask[:max(1, subj_top - int(h * 0.03)), :] = cv2.GC_BGD

    # If temporal median background is provided, pixels near median & outside core face are strong BG
    if bg_median_bgr is not None:
        diff = np.linalg.norm(img_bgr.astype(np.float32) - bg_median_bgr.astype(np.float32), axis=2)
        mask[(diff < 18.0)] = cv2.GC_BGD
        mask[(diff > 45.0) & (np.arange(h)[:, None] > subj_top)] = cv2.GC_PR_FGD

    # Probable foreground: expanded bounding box around head, headphones, shoulders & torso
    p_x1 = max(0, cx - int(fw * 1.35))
    p_x2 = min(w, cx + int(fw * 1.35))
    p_y1 = max(0, fy - int(fh * 0.50))
    mask[p_y1:h, p_x1:p_x2] = np.where(
        mask[p_y1:h, p_x1:p_x2] == cv2.GC_BGD,
        cv2.GC_PR_BGD,
        cv2.GC_PR_FGD,
    )

    # Definite foreground: core face, afro/headset center, and neck/chest V-zone
    f_x1 = max(0, fx + int(fw * 0.12))
    f_x2 = min(w, fx + int(fw * 0.88))
    f_y1 = max(0, fy - int(fh * 0.15))
    f_y2 = min(h, fy + int(fh * 0.90))
    mask[f_y1:f_y2, f_x1:f_x2] = cv2.GC_FGD
    # Torso center down to bottom edge
    t_x1 = max(0, cx - int(fw * 0.72))
    t_x2 = min(w, cx + int(fw * 0.72))
    t_y1 = min(h - 1, fy + int(fh * 0.85))
    mask[t_y1:h, t_x1:t_x2] = cv2.GC_FGD

    bgd_model = np.zeros((1, 65), np.float64)
    fgd_model = np.zeros((1, 65), np.float64)
    cv2.grabCut(img_bgr, mask, None, bgd_model, fgd_model, 6, cv2.GC_INIT_WITH_MASK)

    fg_bin = np.where((mask == cv2.GC_FGD) | (mask == cv2.GC_PR_FGD), 255, 0).astype(np.uint8)

    # Keep only largest connected component (removes isolated purple wall noise)
    n_lbl, labels, stats, _ = cv2.connectedComponentsWithStats(fg_bin, connectivity=8)
    if n_lbl > 1:
        best_lbl = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
        fg_bin = np.where(labels == best_lbl, 255, 0).astype(np.uint8)

    # Close small interior holes inside shirt/headphones
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
    fg_bin = cv2.morphologyEx(fg_bin, cv2.MORPH_CLOSE, kernel)

    # Soft edge feathering without shrinking hair
    alpha = cv2.GaussianBlur(fg_bin.astype(np.float32), (5, 5), 1.2)
    alpha = np.clip((alpha - 25.0) / 215.0 * 255.0, 0, 255).astype(np.uint8)

    rgba = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2BGRA)
    # Fix BGR->RGBA
    rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
    pil_rgb = Image.fromarray(rgb)
    pil_a = Image.fromarray(alpha, mode="L")
    out = pil_rgb.convert("RGBA")
    out.putalpha(pil_a)
    return out


def main():
    for tag, fn in [
        ("c1", "ref_c1_face_51s.png"),
        ("c2", "ref_c2_face_26s.png"),
        ("c3", "ref_c3_face_46s.png"),
    ]:
        p = SCRATCH / fn
        if not p.exists():
            continue
        bgr = cv2.imread(str(p))
        cut = segment_webcam_subject(bgr)
        # Save on bright cyan checkboard/backdrop too so edges are visually obvious
        out_p = SCRATCH / f"_test_cut_{tag}.png"
        cut.save(out_p)
        print("Saved", out_p.name, cut.size)


if __name__ == "__main__":
    main()
