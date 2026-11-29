import numpy as np
import onnxruntime as ort
from pathlib import Path
from PIL import Image, ImageFilter

SCRATCH = Path(r"C:\Users\premc\.gemini\antigravity\brain\009f6489-8ee6-4695-973f-0deb4f4ec8a3\scratch")
ONNX_PATH = SCRATCH / "u2net_human_seg.onnx"

sess = ort.InferenceSession(str(ONNX_PATH), providers=["CPUExecutionProvider"])
in_name = sess.get_inputs()[0].name
print("ONNX input:", in_name, sess.get_inputs()[0].shape)


def cutout_u2net(pil_img: Image.Image) -> Image.Image:
    rgb = pil_img.convert("RGB")
    w, h = rgb.size
    inp_im = rgb.resize((320, 320), Image.Resampling.BILINEAR)
    arr = np.asarray(inp_im, dtype=np.float32) / 255.0
    # ImageNet mean/std normalization standard for rembg u2net_human_seg
    mean = np.array([0.485, 0.456, 0.406], dtype=np.float32)
    std = np.array([0.229, 0.224, 0.225], dtype=np.float32)
    arr = (arr - mean) / std
    arr = np.transpose(arr, (2, 0, 1))[None, :, :, :]

    pred = sess.run(None, {in_name: arr})[0][0, 0]
    p_min, p_max = float(pred.min()), float(pred.max())
    norm = (pred - p_min) / max(1e-6, p_max - p_min)
    alpha = (norm * 255.0).clip(0, 255).astype(np.uint8)
    alpha_im = Image.fromarray(alpha, mode="L").resize((w, h), Image.Resampling.LANCZOS)

    rgba = rgb.convert("RGBA")
    rgba.putalpha(alpha_im)
    return rgba


for tag, fn in [
    ("c1", "ref_c1_face_51s.png"),
    ("c2", "ref_c2_face_26s.png"),
    ("c3", "ref_c3_face_46s.png"),
]:
    p = SCRATCH / fn
    if not p.exists():
        continue
    out = cutout_u2net(Image.open(p))
    out_p = SCRATCH / f"_u2net_cut_{tag}.png"
    out.save(out_p)
    print("Saved", out_p.name)
