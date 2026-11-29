import json, subprocess, sys
from pathlib import Path

SCRATCH = Path(r"C:\Users\premc\.gemini\antigravity\brain\009f6489-8ee6-4695-973f-0deb4f4ec8a3\scratch")
WORK_DIR = Path(r"C:\Users\premc\Videos\Shorts\work_v5_safe")
PICKS = WORK_DIR / "thumb_picks"
PICKS.mkdir(exist_ok=True)
sys.path.insert(0, str(SCRATCH))
import viral_shorts_pipeline_v9 as v9

for mp4 in sorted(WORK_DIR.glob("raw_*.mp4")):
    info = json.loads(subprocess.check_output([
        v9.FFPROBE, "-v", "quiet", "-print_format", "json", "-show_streams", str(mp4)
    ], text=True))
    vs = [s for s in info["streams"] if s["codec_type"] == "video"][0]
    print(f"{mp4.name}: {vs['width']}x{vs['height']} @ {vs['r_frame_rate']}")

# Extract hero game crops & face contact strips
# Note: in split mode (mansion, station, cal), webcam is 782:406:0:888 and center game is 1215:2160:1312:0
# In fullcam (5end pt1/pt2), Kai is centered across 1920:1080:960:360
specs = [
    ("mansion", "raw_mansion_19252_19303.mp4", [18, 22, 30, 38, 44, 48], False),
    ("station", "raw_station_22591_22645.mp4", [5, 14, 22, 32, 42, 49], False),
    ("cal",     "raw_cal_25548_25581.mp4",     [3, 8, 13, 21, 27, 30], False),
    ("5end1",   "raw_5end_pt1_26597_26622.mp4",[6, 10, 12, 14, 17, 21], True),
    ("5end2",   "raw_5end_pt2_26657_26690.mp4",[5, 9, 13, 18, 23, 28], True),
]

for tag, fn, times, is_full in specs:
    mp4 = WORK_DIR / fn
    face_imgs = []
    game_imgs = []
    for t in times:
        f_out = PICKS / f"{tag}_f_{t:02d}s.jpg"
        f_crop = "crop=1920:1080:960:360" if is_full else "crop=782:406:0:888"
        subprocess.run([v9.FFMPEG, "-y", "-ss", str(t), "-i", str(mp4), "-vf", f"{f_crop},scale=480:-1", "-vframes", "1", "-q:v", "2", str(f_out)], capture_output=True)
        face_imgs.append(f_out)
        if not is_full:
            g_out = PICKS / f"{tag}_g_{t:02d}s.jpg"
            subprocess.run([v9.FFMPEG, "-y", "-ss", str(t), "-i", str(mp4), "-vf", "crop=1215:2160:1312:0,scale=360:640", "-vframes", "1", "-q:v", "2", str(g_out)], capture_output=True)
            game_imgs.append(g_out)
    # Assemble quick side-by-side face grid
    from PIL import Image, ImageDraw
    cols = len(face_imgs)
    ims = [Image.open(p) for p in face_imgs]
    w0, h0 = ims[0].size
    grid = Image.new("RGB", (w0 * 3, h0 * 2))
    for i, (im, t) in enumerate(zip(ims, times)):
        gx, gy = (i % 3) * w0, (i // 3) * h0
        grid.paste(im, (gx, gy))
        ImageDraw.Draw(grid).text((gx + 10, gy + 10), f"{t}s", fill=(255, 255, 0))
    grid.save(PICKS / f"_faces_{tag}.jpg", quality=90)
    if game_imgs:
        gims = [Image.open(p) for p in game_imgs]
        gw0, gh0 = gims[0].size
        ggrid = Image.new("RGB", (gw0 * 3, gh0 * 2))
        for i, (im, t) in enumerate(zip(gims, times)):
            gx, gy = (i % 3) * gw0, (i // 3) * gh0
            ggrid.paste(im, (gx, gy))
            ImageDraw.Draw(ggrid).text((gx + 10, gy + 10), f"{t}s", fill=(255, 255, 0))
        ggrid.save(PICKS / f"_games_{tag}.jpg", quality=90)
print("Extracted all grids OK")
