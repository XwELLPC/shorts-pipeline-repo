"""
Viral Shorts Pipeline V7 - Ultimate Viral Edition
==================================================
Key Upgrades:
  1. Even BIGGER Facecam:
     - Speed: 1080x540 edge-to-edge full width on top (y=0..560)
     - Kai: 960x560 massive reaction face on top (y=0..560)
  2. Zero-bar 3:4 Gameplay:
     - 1080x1360 in y=560..1920 with ambient darkened blur background
  3. Word-by-Word Hormozi Karaoke Subtitles:
     - Impact 72pt, uppercase, white + black border, Electric Yellow active pop
     - Anchored at pos(540, 990)
  4. Ultra High-CTR Viral Thumbnails (1080x1920):
     - Boosted vibrance/contrast, neon yellow border, curiosity hook text banner
  5. Dedicated 'Titles_and_Thumbnails' folder with complete upload guide & metadata
"""

import subprocess
import json
import os
import sys
import shutil
import re
import textwrap
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageEnhance
import numpy as np

# ─── PATHS ───────────────────────────────────────────────────────────────────
FFMPEG_BIN = r"C:\Users\premc\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.0.2-full_build\bin"
FFMPEG = str(Path(FFMPEG_BIN) / "ffmpeg.exe")
FFPROBE = str(Path(FFMPEG_BIN) / "ffprobe.exe")
OUTPUT_DIR = Path(r"C:\Users\premc\Videos\Shorts")
TITLES_AND_THUMBNAILS_DIR = OUTPUT_DIR / "Titles_and_Thumbnails"
WORK_DIR = OUTPUT_DIR / "work_v7"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
TITLES_AND_THUMBNAILS_DIR.mkdir(parents=True, exist_ok=True)
WORK_DIR.mkdir(parents=True, exist_ok=True)

# ─── CONSTANTS ───────────────────────────────────────────────────────────────
CANVAS_W, CANVAS_H = 1080, 1920
FONT_NAME = "Impact"
FONT_SIZE = 72
CLIP_DURATION = 55
SUB_Y = 990

TARGETS = [
    # --- VIDEO 1: IShowSpeed Early Access GTA 6 ---
    {
        "url": "https://www.youtube.com/watch?v=qSyo5d-dVzA",
        "video_tag": "v1_speed_early",
        "creator": "speed",
        "facecam_crop": "crop=380:185:5:465",
        "facecam_scale": "scale=1080:540",
        "facecam_pos": "overlay=0:10",
        "gameplay_crop": "crop=1440:1080:400:0",
        "gameplay_scale": "scale=1080:1360",
        "gameplay_pos": "overlay=0:560",
        "clips": [
            {
                "id": "c1",
                "start": 36400, "end": 36455,
                "title": "SPEED GETS ARRESTED BY GTA 6 POLICE! 💀🚨 #shorts #gta6 #ishowspeed",
                "hook_line1": "SPEED GETS ARRESTED?!",
                "hook_line2": "GTA 6 POLICE OUT OF CONTROL 🚨",
            },
            {
                "id": "c2",
                "start": 320, "end": 375,
                "title": "SPEED WAITED HIS ENTIRE LIFE FOR THIS MOMENT! 😭🔥 #shorts #gta6 #ishowspeed",
                "hook_line1": "WAITING MY WHOLE LIFE?!",
                "hook_line2": "GTA 6 IS FINALLY HERE 😭🔥",
            },
            {
                "id": "c3",
                "start": 33380, "end": 33435,
                "title": "SPEED FAILS THE HEIST & RAGES AT CHAT! 🤬💥 #shorts #gta6 #ishowspeed",
                "hook_line1": "HE BROKE HIS DESK?!",
                "hook_line2": "MISSION FAILED RAGE 🤬💥",
            },
        ],
    },
    # --- VIDEO 2: IShowSpeed Day 2 GTA 6 ---
    {
        "url": "https://www.youtube.com/watch?v=hwSg39yIBGU",
        "video_tag": "v2_speed_day2",
        "creator": "speed",
        "facecam_crop": "crop=380:185:5:465",
        "facecam_scale": "scale=1080:540",
        "facecam_pos": "overlay=0:10",
        "gameplay_crop": "crop=1440:1080:400:0",
        "gameplay_scale": "scale=1080:1360",
        "gameplay_pos": "overlay=0:560",
        "clips": [
            {
                "id": "c1",
                "start": 44100, "end": 44155,
                "title": "SPEED TRIES TO STEAL A CHICKEN IN GTA 6! 🐔🤣 #shorts #gta6 #ishowspeed",
                "hook_line1": "STEALING A CHICKEN?!",
                "hook_line2": "WEIRDEST GTA 6 MISSION 🐔🤣",
            },
            {
                "id": "c2",
                "start": 24370, "end": 24425,
                "title": "SPEED FINDS A FOOTBALL IN VICE CITY! (SIUUU) ⚽️🐐 #shorts #gta6 #ishowspeed",
                "hook_line1": "RONALDO IN GTA 6?!",
                "hook_line2": "SPEED FINDS A SOCCER BALL ⚽️🐐",
            },
            {
                "id": "c3",
                "start": 61350, "end": 61405,
                "title": "SPEED SAVES AN NPC FROM GETTING RUN OVER! 😱🚂 #shorts #gta6 #ishowspeed",
                "hook_line1": "GET OFF THE TRACKS!!",
                "hook_line2": "SAVING AN NPC GONE WRONG 😱🚂",
            },
        ],
    },
    # --- VIDEO 3: Kai Cenat Day 1 GTA 6 ---
    {
        "url": "https://www.youtube.com/watch?v=H-4PyJlhI9g",
        "video_tag": "v3_kai_day1",
        "creator": "kai",
        "facecam_crop": "crop=460:300:1440:760",
        "facecam_scale": "scale=960:560",
        "facecam_pos": "overlay=60:0",
        "gameplay_crop": "crop=1440:1080:0:0",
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
    },
]

PROPER_NOUNS = {
    "ishowspeed": "IShowSpeed", "speed": "Speed", "gta": "GTA", "gta6": "GTA 6",
    "rockstar": "Rockstar", "lucia": "Lucia", "jason": "Jason", "trevor": "Trevor",
    "michael": "Michael", "franklin": "Franklin", "chat": "Chat", "kai": "Kai",
    "cenat": "Cenat", "vice": "Vice", "city": "City", "ronaldo": "Ronaldo",
    "siuuu": "SIUUU", "busted": "BUSTED", "wasted": "WASTED",
}

HALLUCINATION_TOKENS = re.compile(
    r"\[(Music|Applause|Laughter|BLANK_AUDIO|silence|noise)\]", re.IGNORECASE
)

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

def clean_word(w: str) -> str:
    w = HALLUCINATION_TOKENS.sub("", w).strip(" .,!?-")
    lower = w.lower()
    return PROPER_NOUNS.get(lower, w) if w else ""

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

    valid = []
    for ws, we, wt in words:
        cleaned = clean_word(wt)
        if cleaned:
            valid.append((ws, we, cleaned))

    phrases = []
    current = []
    for ws, we, wt in valid:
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

def transcribe_audio(pcm_data: np.ndarray, model, prompt: str) -> list:
    segs, _ = model.transcribe(
        pcm_data,
        language="en",
        word_timestamps=True,
        initial_prompt=prompt,
        beam_size=5,
        temperature=0.0,
        condition_on_previous_text=True,
        vad_filter=True,
        vad_parameters={"min_silence_duration_ms": 300}
    )
    words = []
    for seg in segs:
        if seg.words:
            for w in seg.words:
                words.append((w.start, w.end, w.word.strip()))
    return words

def build_filter_graph(cfg: dict, sub_path: str) -> str:
    sub_esc = sub_path.replace("\\", "/").replace("C:/", "C\\:/")
    fc_crop = cfg["facecam_crop"]
    fc_scale = cfg["facecam_scale"]
    fc_pos = cfg["facecam_pos"]
    gp_crop = cfg["gameplay_crop"]
    gp_scale = cfg["gameplay_scale"]
    gp_pos = cfg["gameplay_pos"]

    return (
        # 1. Ambient blurred background
        "[0:v]scale=1080:1920:force_original_aspect_ratio=increase,"
        "crop=1080:1920,boxblur=25:2,eq=brightness=-0.15,setpts=PTS-STARTPTS[bg];"
        # 2. Enlarged facecam (Bigger dominant reaction)
        f"[0:v]{fc_crop},{fc_scale},setpts=PTS-STARTPTS[face];"
        # 3. Gameplay window
        f"[0:v]{gp_crop},{gp_scale},setpts=PTS-STARTPTS[play];"
        # 4. Compose
        f"[bg][face]{fc_pos}[mid];"
        f"[mid][play]{gp_pos},"
        f"subtitles='{sub_esc}',"
        "setpts=PTS-STARTPTS[out]"
    )

def create_viral_thumbnail(frame_path: str, out_thumb_path: str, line1: str, line2: str):
    """
    Renders a high-CTR vertical YouTube Shorts thumbnail:
      - 1080x1920 canvas
      - Color vibrance boosted (+35%), contrast boosted (+20%)
      - Glowing neon yellow 12px outer border
      - High-impact curiosity banner pill with 84pt Impact Electric Yellow text
    """
    im = Image.open(frame_path)
    im = im.resize((1080, 1920), Image.Resampling.LANCZOS)

    # Enhance colors & contrast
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

    # Banner pill position in open mid space (y=770..950)
    b_y1 = 780
    b_y2 = 960

    # Draw dark translucent backdrop pill
    draw.rectangle([(40, b_y1), (1040, b_y2)], fill=(0, 0, 0, 230), outline=(255, 230, 0), width=6)

    # Text overlays with heavy black stroke
    draw.text((540, b_y1 + 45), line1, font=font_large, fill=(255, 230, 0), anchor="mm", stroke_width=8, stroke_fill=(0, 0, 0))
    draw.text((540, b_y1 + 130), line2, font=font_sub, fill=(255, 255, 255), anchor="mm", stroke_width=6, stroke_fill=(0, 0, 0))

    # Outer neon yellow border
    draw.rectangle([(0, 0), (1079, 1919)], outline=(255, 230, 0), width=12)

    im.save(out_thumb_path, quality=95)

def main():
    from faster_whisper import WhisperModel
    print("=" * 65)
    print("  VIRAL SHORTS PIPELINE V7 - ULTIMATE VIRAL PACKAGING")
    print("=" * 65)

    print("\n[Init] Loading Whisper small model...")
    model = WhisperModel("small", compute_type="int8")

    all_deliverables = []

    for v_idx, target in enumerate(TARGETS, 1):
        v_url = target["url"]
        v_tag = target["video_tag"]
        creator = target["creator"]
        print(f"\n{'='*65}\n  PROCESSING VIDEO {v_idx}/3: {v_tag} ({creator.upper()})\n{'='*65}")

        for c_idx, clip in enumerate(target["clips"], 1):
            cid = clip["id"]
            start_s = clip["start"]
            end_s = clip["end"]
            title = clip["title"]
            line1 = clip["hook_line1"]
            line2 = clip["hook_line2"]

            out_name = f"{v_tag}_{cid}_{start_s}s-{end_s}s.mp4"
            out_mp4 = OUTPUT_DIR / out_name
            thumb_name = f"{v_tag}_{cid}_thumb.jpg"
            thumb_path = TITLES_AND_THUMBNAILS_DIR / thumb_name
            raw_mp4 = WORK_DIR / f"raw_{v_tag}_{cid}.mp4"
            sub_ass = WORK_DIR / f"sub_{v_tag}_{cid}.ass"
            temp_frame = WORK_DIR / f"frame_{v_tag}_{cid}.jpg"

            print(f"\n--- Clip {v_idx}.{c_idx}/9: [{line1}] ({start_s}s–{end_s}s) ---")

            # 1. Download slice if not cached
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
            vocab_prompt = f"GTA 6, Vice City, {creator.capitalize()}, Lucia, Jason, cops, busted, insane, bro, chat, screaming"
            words = transcribe_audio(pcm, model, vocab_prompt)

            # 3. ASS subtitles
            ass_content = build_ass(words, sub_y=SUB_Y)
            sub_ass.write_text(ass_content, encoding="utf-8")

            # 4. Render with V7 Bigger Facecam
            print(f"  Rendering V7 Short ({out_name})...")
            vf = build_filter_graph(target, str(sub_ass))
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

            # 5. Extract raw frame at peak expression
            run_cmd([
                FFMPEG, "-y",
                "-ss", "00:00:15",
                "-i", str(out_mp4),
                "-vframes", "1",
                "-q:v", "2",
                str(temp_frame)
            ])

            # 6. Build High-CTR Viral Thumbnail with bold overlays & neon border
            print(f"  Packaging High-CTR Thumbnail: {thumb_name}...")
            create_viral_thumbnail(str(temp_frame), str(thumb_path), line1, line2)

            # 7. Verify Rule A
            verify_rule_a(out_mp4)
            size_mb = out_mp4.stat().st_size / 1_048_576
            print(f"  ✓ COMPLETE: {out_name} ({size_mb:.1f} MB)")

            all_deliverables.append({
                "file": out_name,
                "size_mb": round(size_mb, 1),
                "duration": CLIP_DURATION,
                "title": title,
                "thumbnail": str(thumb_path),
                "thumb_name": thumb_name,
                "hook_line1": line1,
                "hook_line2": line2,
                "video_url": v_url,
                "timestamps": f"{start_s}s–{end_s}s"
            })

    # Cleanup work directory
    print("\n[Cleanup] Purging temporary work directory...")
    shutil.rmtree(WORK_DIR, ignore_errors=True)
    old_thumb = OUTPUT_DIR / "thumbnails"
    if old_thumb.exists():
        shutil.rmtree(old_thumb, ignore_errors=True)

    # 8. Write TITLES_AND_UPLOAD_GUIDE.md inside Titles_and_Thumbnails
    guide_path = TITLES_AND_THUMBNAILS_DIR / "TITLES_AND_UPLOAD_GUIDE.md"
    guide_lines = [
        "# 🚀 YOUTUBE SHORTS VIRAL PACKAGING & UPLOAD GUIDE\n\n",
        "This folder contains the **high-CTR viral thumbnails** and the **optimized upload metadata** for all 9 shorts.\n\n",
        "## Upload Metadata & Thumbnail Map\n\n",
    ]
    for idx, d in enumerate(all_deliverables, 1):
        guide_lines.append(f"### Short {idx}: {d['file']}\n")
        guide_lines.append(f"- **Optimized Title:** `{d['title']}`\n")
        guide_lines.append(f"- **Thumbnail Asset:** `{d['thumb_name']}`\n")
        guide_lines.append(f"- **Visual Hook:** `{d['hook_line1']}` — `{d['hook_line2']}`\n")
        guide_lines.append(f"- **Timestamps:** `{d['timestamps']}` from [{d['video_url']}]({d['video_url']})\n")
        guide_lines.append(f"- **Recommended Hashtags:** `#shorts #gta6 #gaming #viral #trending #funny`\n\n")

    guide_path.write_text("".join(guide_lines), encoding="utf-8")

    # Also write plain text titles.txt
    titles_txt = TITLES_AND_THUMBNAILS_DIR / "titles.txt"
    with open(titles_txt, "w", encoding="utf-8") as f:
        for idx, d in enumerate(all_deliverables, 1):
            f.write(f"--- SHORT {idx}: {d['file']} ---\n")
            f.write(f"TITLE: {d['title']}\n")
            f.write(f"THUMBNAIL: {d['thumb_name']}\n\n")

    print("\n" + "=" * 65)
    print("  PIPELINE V7 COMPLETE! DELIVERABLES READY IN:")
    print("  Videos: " + str(OUTPUT_DIR))
    print("  Titles & Thumbnails: " + str(TITLES_AND_THUMBNAILS_DIR))
    print("=" * 65)

if __name__ == "__main__":
    main()
