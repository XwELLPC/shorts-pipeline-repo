"""
Fix Kai Cenat Clips & Thumbnails
=================================
Corrects Kai's exact facecam crop to:
  crop=385:215:0:430 (left side, where Kai's webcam actually is)
  scale=1000:560 (centered at x=40, y=0)
  gameplay_crop=crop=1440:1080:400:0 (skips left-side webcam)
  gameplay_scale=scale=1080:1360 (y=560..1920)
"""

import subprocess
import json
import os
import sys
import shutil
import textwrap
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageEnhance
import numpy as np

FFMPEG_BIN = r"C:\Users\premc\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.0.2-full_build\bin"
FFMPEG = str(Path(FFMPEG_BIN) / "ffmpeg.exe")
FFPROBE = str(Path(FFMPEG_BIN) / "ffprobe.exe")
OUTPUT_DIR = Path(r"C:\Users\premc\Videos\Shorts")
TITLES_AND_THUMBNAILS_DIR = OUTPUT_DIR / "Titles_and_Thumbnails"
WORK_DIR = OUTPUT_DIR / "work_kai_fix"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
TITLES_AND_THUMBNAILS_DIR.mkdir(parents=True, exist_ok=True)
WORK_DIR.mkdir(parents=True, exist_ok=True)

CANVAS_W, CANVAS_H = 1080, 1920
FONT_NAME = "Impact"
FONT_SIZE = 72
CLIP_DURATION = 55
SUB_Y = 990

KAI_TARGET = {
    "url": "https://www.youtube.com/watch?v=H-4PyJlhI9g",
    "video_tag": "v3_kai_day1",
    "creator": "kai",
    # Exact left-side crop for Kai's stream overlay:
    "facecam_crop": "crop=385:215:0:430",
    "facecam_scale": "scale=1000:560",
    "facecam_pos": "overlay=40:0",
    # Gameplay shifted to x=400 to cut out left-side webcam:
    "gameplay_crop": "crop=1440:1080:400:0",
    "gameplay_scale": "scale=1080:1360",
    "gameplay_pos": "overlay=0:560",
    "clips": [
        {
            "id": "c1",
            "start": 7810, "end": 7865,
            "title": "KAI CENAT'S FIRST GTA 6 POLICE CHASE! 🚨😂 #shorts #gta6 #kaicenat",
            "hook_line1": "5-STAR POLICE CHASE?!",
            "hook_line2": "KAI FELL OUT HIS CHAIR 🚨😂",
        },
        {
            "id": "c2",
            "start": 2930, "end": 2985,
            "title": "KAI CENAT ENCOUNTERS CRAZY VICE CITY NPC! 💀🌴 #shorts #gta6 #kaicenat",
            "hook_line1": "WEIRDEST NPC EVER?!",
            "hook_line2": "VICE CITY IS NOT REAL 💀🌴",
        },
        {
            "id": "c3",
            "start": 11000, "end": 11055,
            "title": "KAI CENAT REACTS TO CRAZY GTA 6 COMBAT! 🤯💥 #shorts #gta6 #kaicenat",
            "hook_line1": "HE DID NOT SURVIVE!!",
            "hook_line2": "NEW GTA 6 COMBAT PHYSICS 🤯💥",
        },
    ],
}

def run_cmd(cmd, **kwargs):
    print("  $", " ".join(str(c) for c in cmd))
    return subprocess.run(cmd, check=True, **kwargs)

def ffprobe_json(path):
    r = subprocess.run(
        [FFPROBE, "-v", "quiet", "-print_format", "json", "-show_streams", str(path)],
        capture_output=True, text=True, check=True
    )
    return json.loads(r.stdout)

def verify_rule_a(path):
    info = ffprobe_json(path)
    for s in info.get("streams", []):
        st = float(s.get("start_time", 0))
        ctype = s.get("codec_type", "")
        if st > 0.05:
            print(f"  ⚠ WARNING: {ctype} stream start_time={st:.6f}")
        else:
            print(f"  ✓ Rule A OK: {ctype} stream start_time={st:.6f}")

def pcm_from_file(fp: Path, sr=16000) -> np.ndarray:
    out = subprocess.check_output(
        [FFMPEG, "-nostdin", "-threads", "0", "-i", str(fp),
         "-f", "s16le", "-ac", "1", "-acodec", "pcm_s16le", "-ar", str(sr), "-"],
        stderr=subprocess.DEVNULL
    )
    return np.frombuffer(out, np.int16).astype(np.float32) / 32768.0

def format_ts(sec: float) -> str:
    sec = max(0.0, sec)
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = sec % 60
    return f"{h}:{m:02d}:{s:05.2f}"

def build_ass(words: list, sub_y: int = SUB_Y) -> str:
    header = textwrap.dedent(f"""\
        [Script Info]
        ScriptType: v4.00+
        PlayResX: {CANVAS_W}
        PlayResY: {CANVAS_H}
        ScaledBorderAndShadow: yes

        [V4+ Styles]
        Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
        Style: Default,{FONT_NAME},{FONT_SIZE},&H00FFFFFF,&H000000FF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,5,1,2,10,10,10,1

        [Events]
        Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
    """)

    phrases = []
    current = []
    for ws, we, wt in words:
        wt = wt.strip(" .,!?-")
        if not wt: continue
        if current:
            gap = ws - current[-1][1]
            if gap > 0.4 or len(current) >= 3:
                phrases.append(current)
                current = []
        current.append((ws, we, wt))
    if current:
        phrases.append(current)

    events = []
    for phrase in phrases:
        for active_i, (aws, awe, awt) in enumerate(phrase):
            parts = []
            for j, (_, _, wt2) in enumerate(phrase):
                word_up = wt2.upper()
                if j == active_i:
                    parts.append(r"{\c&H00FFFF&\fscx115\fscy115}" + word_up + r"{\c&HFFFFFF&\fscx100\fscy100}")
                else:
                    parts.append(word_up)
            line = "{\\pos(540," + str(sub_y) + ")\\an5}" + " ".join(parts)
            events.append(f"Dialogue: 0,{format_ts(aws)},{format_ts(awe)},Default,,0,0,0,,{line}")

    return header + "\n".join(events) + "\n"

def build_filter_graph(cfg: dict, sub_path: str) -> str:
    sub_esc = sub_path.replace("\\", "/").replace("C:/", "C\\:/")
    fc_crop = cfg["facecam_crop"]
    fc_scale = cfg["facecam_scale"]
    fc_pos = cfg["facecam_pos"]
    gp_crop = cfg["gameplay_crop"]
    gp_scale = cfg["gameplay_scale"]
    gp_pos = cfg["gameplay_pos"]

    return (
        "[0:v]scale=1080:1920:force_original_aspect_ratio=increase,"
        "crop=1080:1920,boxblur=25:2,eq=brightness=-0.15,setpts=PTS-STARTPTS[bg];"
        f"[0:v]{fc_crop},{fc_scale},setpts=PTS-STARTPTS[face];"
        f"[0:v]{gp_crop},{gp_scale},setpts=PTS-STARTPTS[play];"
        f"[bg][face]{fc_pos}[mid];"
        f"[mid][play]{gp_pos},"
        f"subtitles='{sub_esc}',"
        "setpts=PTS-STARTPTS[out]"
    )

def create_viral_thumbnail(frame_path: str, out_thumb_path: str, line1: str, line2: str):
    im = Image.open(frame_path)
    im = im.resize((1080, 1920), Image.Resampling.LANCZOS)

    enhancer_col = ImageEnhance.Color(im)
    im = enhancer_col.enhance(1.35)
    enhancer_con = ImageEnhance.Contrast(im)
    im = enhancer_con.enhance(1.20)

    draw = ImageDraw.Draw(im)
    font_path = "C:/Windows/Fonts/impact.ttf"
    try:
        font_large = ImageFont.truetype(font_path, 86)
        font_sub = ImageFont.truetype(font_path, 52)
    except:
        font_large = ImageFont.load_default()
        font_sub = font_large

    b_y1 = 780
    b_y2 = 960

    draw.rectangle([(40, b_y1), (1040, b_y2)], fill=(0, 0, 0, 230), outline=(255, 230, 0), width=6)
    draw.text((540, b_y1 + 45), line1, font=font_large, fill=(255, 230, 0), anchor="mm", stroke_width=8, stroke_fill=(0, 0, 0))
    draw.text((540, b_y1 + 130), line2, font=font_sub, fill=(255, 255, 255), anchor="mm", stroke_width=6, stroke_fill=(0, 0, 0))
    draw.rectangle([(0, 0), (1079, 1919)], outline=(255, 230, 0), width=12)

    im.save(out_thumb_path, quality=95)

def main():
    from faster_whisper import WhisperModel
    print("=" * 65)
    print("  FIXING KAI CENAT CLIPS (EXACT FACECAM CROP + THUMBNAILS)")
    print("=" * 65)

    model = WhisperModel("small", compute_type="int8")

    v_url = KAI_TARGET["url"]
    v_tag = KAI_TARGET["video_tag"]

    for c_idx, clip in enumerate(KAI_TARGET["clips"], 1):
        cid = clip["id"]
        start_s = clip["start"]
        end_s = clip["end"]
        line1 = clip["hook_line1"]
        line2 = clip["hook_line2"]

        out_name = f"{v_tag}_{cid}_{start_s}s-{end_s}s.mp4"
        out_mp4 = OUTPUT_DIR / out_name
        thumb_name = f"{v_tag}_{cid}_thumb.jpg"
        thumb_path = TITLES_AND_THUMBNAILS_DIR / thumb_name
        raw_mp4 = WORK_DIR / f"raw_{v_tag}_{cid}.mp4"
        sub_ass = WORK_DIR / f"sub_{v_tag}_{cid}.ass"
        temp_frame = WORK_DIR / f"frame_{v_tag}_{cid}.jpg"

        print(f"\n--- Kai Clip {c_idx}/3: [{line1}] ({start_s}s–{end_s}s) ---")

        # 1. Download slice
        if not raw_mp4.exists():
            print(f"  Downloading slice ({start_s}s–{end_s}s)...")
            run_cmd([
                "yt-dlp",
                "--download-sections", f"*{start_s}-{end_s}",
                "-f", "399+251/303+251/bv*[height<=1080]+ba",
                "--merge-output-format", "mp4",
                "-o", str(raw_mp4),
                v_url
            ])

        # 2. Transcribe
        print("  Transcribing audio with Whisper small...")
        pcm = pcm_from_file(raw_mp4, sr=16000)
        segs, _ = model.transcribe(
            pcm, language="en", word_timestamps=True,
            initial_prompt="Kai Cenat, GTA 6, Vice City, cops, busted, Lucia, Jason, chat, screaming",
            beam_size=5, temperature=0.0
        )
        words = []
        for seg in segs:
            if seg.words:
                for w in seg.words:
                    words.append((w.start, w.end, w.word.strip()))

        # 3. Subtitles
        ass_content = build_ass(words, sub_y=SUB_Y)
        sub_ass.write_text(ass_content, encoding="utf-8")

        # 4. Render with FIXED Facecam & Gameplay
        print(f"  Rendering Kai Short with EXACT facecam ({out_name})...")
        vf = build_filter_graph(KAI_TARGET, str(sub_ass))
        run_cmd([
            FFMPEG, "-y",
            "-i", str(raw_mp4),
            "-filter_complex", vf,
            "-map", "[out]", "-map", "0:a",
            "-af", "asetpts=PTS-STARTPTS,aresample=async=1:first_pts=0",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k",
            "-s", "1080x1920",
            str(out_mp4)
        ])

        # 5. Extract frame at peak expression
        run_cmd([
            FFMPEG, "-y",
            "-ss", "00:00:15",
            "-i", str(out_mp4),
            "-vframes", "1",
            "-q:v", "2",
            str(temp_frame)
        ])

        # 6. Generate Viral Thumbnail
        print(f"  Generating High-CTR Thumbnail with Kai's Face: {thumb_name}...")
        create_viral_thumbnail(str(temp_frame), str(thumb_path), line1, line2)

        # 7. Verify Rule A
        verify_rule_a(out_mp4)
        size_mb = out_mp4.stat().st_size / 1_048_576
        print(f"  ✓ COMPLETE: {out_name} ({size_mb:.1f} MB)")

    # Cleanup work directory
    shutil.rmtree(WORK_DIR, ignore_errors=True)
    print("\n" + "=" * 65)
    print("  ALL 3 KAI CENAT SHORTS & THUMBNAILS FIXED & RE-RENDERED!")
    print("=" * 65)

if __name__ == "__main__":
    main()
