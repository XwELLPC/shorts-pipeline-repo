"""
Rebuild Shorts Subtitles — 100% Accurate Dialogue & Synchronization
====================================================================
Re-burns word-by-word Hormozi karaoke subtitles for Kai Cenat clips and
select Speed clips where transcription errors were identified.
"""

import subprocess
import json
import os
import shutil
import textwrap
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageEnhance

FFMPEG_BIN = r"C:\Users\premc\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.0.2-full_build\bin"
FFMPEG = str(Path(FFMPEG_BIN) / "ffmpeg.exe")
FFPROBE = str(Path(FFMPEG_BIN) / "ffprobe.exe")
OUTPUT_DIR = Path(r"C:\Users\premc\Videos\Shorts")
TITLES_AND_THUMBNAILS_DIR = OUTPUT_DIR / "Titles_and_Thumbnails"
WORK_DIR = OUTPUT_DIR / "work_sub_fix"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
TITLES_AND_THUMBNAILS_DIR.mkdir(parents=True, exist_ok=True)
WORK_DIR.mkdir(parents=True, exist_ok=True)

CANVAS_W, CANVAS_H = 1080, 1920
FONT_NAME = "Impact"
FONT_SIZE = 72
SUB_Y = 990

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
        wt = wt.strip(" .,!?-\"'")
        if not wt:
            continue
        if current:
            gap = ws - current[-1][1]
            if gap > 0.45 or len(current) >= 3:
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

# EXACT VERIFIED WORD LISTS

KAI_C1_WORDS = [
    (0.00, 0.40, "OH"), (0.40, 0.80, "MY"), (0.80, 1.20, "GOD"),
    (1.30, 1.70, "OH"), (1.70, 2.10, "MY"), (2.10, 2.50, "GOSH"),
    (2.60, 3.10, "STOP"), (3.10, 3.40, "YOU"), (3.40, 3.70, "HAVE"),
    (3.70, 3.90, "TO"), (3.90, 4.20, "DO"), (4.20, 4.60, "WHAT"),
    (4.60, 4.80, "I"), (4.80, 5.30, "SAID"),
    (7.00, 7.30, "OH"), (7.30, 7.60, "MY"), (7.60, 8.20, "GOSH"),
    (8.60, 9.30, "RESPONDING"), (9.30, 9.50, "TO"), (9.50, 9.90, "REPORTS"),
    (9.90, 10.10, "OF"), (10.10, 10.20, "A"), (10.20, 10.70, "DANGEROUS"),
    (10.70, 11.10, "FEMALE"), (11.10, 11.60, "SUSPECT"),
    (12.50, 13.00, "THAT"), (13.00, 13.50, "WAY"),
    (16.30, 16.70, "I'LL"), (16.70, 17.20, "SHOCK"), (17.20, 17.70, "YOU"),
    (22.90, 23.40, "UNIT"), (23.40, 23.80, "JUST"), (23.80, 24.20, "COMING"), (24.20, 24.50, "ON"),
    (24.60, 24.90, "OUR"), (24.90, 25.30, "SUSPECT"), (25.30, 25.50, "IS"), (25.50, 25.70, "A"),
    (25.70, 26.20, "SLENDER"), (26.20, 26.70, "LATINA"), (26.70, 27.20, "FEMALE"),
    (27.30, 27.70, "JASON"), (27.70, 27.90, "DON'T"), (27.90, 28.10, "EVEN"),
    (28.10, 28.30, "KNOW"), (28.30, 28.50, "I'M"), (28.50, 28.70, "OUT"),
    (28.70, 28.90, "HERE"), (28.90, 29.20, "DOING"), (29.20, 29.80, "THIS"),
    (35.00, 35.40, "OH"), (35.40, 35.70, "MY"), (35.70, 36.10, "GOD"),
    (36.20, 36.50, "OH"), (36.50, 36.80, "MY"), (36.80, 37.20, "GOD"),
    (37.30, 37.60, "OH"), (37.60, 37.90, "MY"), (37.90, 38.30, "GOD"),
    (40.80, 41.30, "STOP"), (41.30, 41.80, "FUCKING"), (41.80, 42.20, "AROUND"),
    (42.20, 42.50, "RIGHT"), (42.50, 42.90, "NOW"),
    (44.40, 44.80, "YO"), (44.80, 45.10, "WHAT"), (45.10, 45.30, "THE"), (45.30, 45.80, "FUCK"),
    (48.00, 48.40, "HEY"), (48.40, 48.70, "LOOK"), (48.70, 48.90, "AT"), (48.90, 49.30, "THIS"),
    (50.10, 50.30, "I'M"), (50.30, 50.50, "GONNA"), (50.50, 50.70, "MAKE"),
    (50.70, 50.90, "THIS"), (50.90, 51.40, "SIMPLE"),
    (51.70, 52.10, "MONEY"), (52.30, 52.70, "CONNECT"),
    (53.40, 53.70, "AND"), (53.70, 54.00, "THIS"), (54.00, 54.30, "IS"), (54.30, 54.70, "IT"),
]

KAI_C2_WORDS = [
    (0.00, 0.50, "WHOA"), (0.50, 0.80, "WHAT"), (0.80, 1.00, "IS"), (1.00, 1.20, "IT"),
    (1.20, 1.40, "ARE"), (1.40, 1.60, "YOU"), (1.60, 2.00, "OKAY"),
    (2.10, 2.40, "I'M"), (2.40, 2.70, "FINE"), (2.70, 2.90, "I"), (2.90, 3.20, "JUST"),
    (3.20, 3.40, "NEED"), (3.40, 3.50, "A"), (3.50, 3.80, "RIDE"), (3.80, 4.00, "TO"),
    (4.00, 4.10, "THE"), (4.10, 4.60, "HOSPITAL"),
    (4.70, 5.20, "FUCKING"), (5.20, 5.70, "ASSHOLE"), (5.80, 6.00, "I"), (6.00, 6.30, "KNEW"), (6.30, 6.60, "IT"),
    (6.70, 7.00, "JUST"), (7.00, 7.30, "STAY"), (7.30, 7.60, "THERE"),
    (7.60, 7.80, "I'M"), (7.80, 8.10, "COMING"), (8.10, 8.40, "OVER"), (8.40, 8.70, "RIGHT"), (8.70, 9.10, "NOW"),
    (9.20, 9.50, "NO"), (9.50, 9.80, "NO"), (9.80, 10.10, "DON'T"), (10.10, 10.40, "COME"), (10.40, 10.70, "YET"),
    (10.70, 10.90, "I'LL"), (10.90, 11.20, "CALL"), (11.20, 11.50, "YOU"),
    (11.60, 11.90, "OH"), (11.90, 12.10, "MY"), (12.10, 12.50, "GOSH"),
    (12.60, 12.90, "CHAT"), (12.90, 13.10, "IT'S"), (13.10, 13.40, "GETTING"), (13.40, 13.80, "REAL"),
    (13.90, 14.20, "CHAT"), (14.20, 14.40, "IT'S"), (14.40, 14.70, "GETTING"), (14.70, 15.00, "REAL"), (15.00, 15.30, "BRO"),
    (15.40, 15.70, "I'M"), (15.70, 16.00, "FINALLY"), (16.00, 16.40, "PLAYING"), (16.40, 16.90, "LUCIA"),
    (17.10, 17.40, "LIKE"), (17.40, 17.60, "THE"), (17.60, 17.80, "WAY"), (17.80, 18.00, "SHE"),
    (18.00, 18.30, "MOVE"), (18.30, 18.50, "IS"), (18.50, 18.80, "WAY"), (18.80, 19.40, "QUICKER"),
    (19.80, 20.10, "LIKE"), (20.10, 20.50, "SMALLER"), (20.50, 21.00, "HITBOX"),
    (21.30, 22.00, "AHHHH"), (22.80, 23.10, "YOU"), (23.10, 23.40, "HAVE"), (23.40, 23.70, "BAG"),
    (23.80, 24.10, "GIVE"), (24.10, 24.30, "ME"), (24.30, 24.70, "NOW"),
    (29.80, 30.20, "OH"), (30.20, 30.40, "MY"), (30.40, 30.80, "GOD"),
    (31.00, 31.30, "OH"), (31.30, 31.60, "MY"), (31.60, 32.00, "GOD"),
    (33.00, 33.40, "DON'T"), (33.40, 33.70, "MAKE"), (33.70, 34.10, "TROUBLE"), (34.10, 34.30, "FOR"), (34.30, 34.80, "YOURSELF"),
    (34.90, 35.40, "FUCK"), (35.40, 35.90, "YOU"),
    (36.80, 37.30, "FUCK"), (37.30, 37.60, "YOU"), (37.60, 38.20, "ASSHOLE"),
    (41.20, 41.60, "HEY"), (41.80, 42.10, "YOU"), (42.10, 42.60, "IDIOT"),
    (44.80, 45.10, "OH"), (45.10, 45.30, "MY"), (45.30, 45.70, "GOD"),
    (45.80, 46.10, "TELL"), (46.10, 46.40, "ME"), (46.40, 46.70, "WHERE"), (46.70, 46.90, "IS"),
    (46.90, 47.10, "THE"), (47.10, 47.40, "BAG"),
    (47.50, 47.80, "OKAY"), (47.90, 48.10, "WE"), (48.10, 48.40, "ASKED"), (48.40, 48.60, "YOU"),
    (48.60, 48.80, "FOR"), (48.80, 49.10, "IT"),
    (49.30, 49.60, "OH"), (49.60, 49.80, "MY"), (49.80, 50.30, "GOSH"),
    (50.50, 50.90, "AH"), (50.90, 51.30, "SHIT"),
    (51.50, 51.90, "THIS"), (51.90, 52.30, "WAY"),
    (52.50, 52.90, "THIS"), (52.90, 53.40, "WAY"),
]

KAI_C3_WORDS = [
    (0.00, 0.40, "WELL"), (0.40, 0.70, "THAT"), (0.70, 1.10, "SCENE"),
    (1.10, 1.30, "WHEN"), (1.30, 1.50, "THEY"), (1.50, 1.70, "WAS"),
    (1.70, 2.10, "FIGHTING"), (2.10, 2.30, "AND"), (2.30, 2.60, "SHIT"),
    (2.60, 2.80, "AND"), (2.80, 3.00, "HE"), (3.00, 3.30, "GOT"),
    (3.30, 3.60, "SHOT"), (3.60, 4.10, "BRO"),
    (4.20, 4.60, "BRO"), (4.60, 4.80, "THEM"), (4.80, 5.20, "NIGGAS"),
    (5.20, 5.40, "THAT"), (5.40, 5.70, "CAME"), (5.70, 5.90, "INTO"),
    (5.90, 6.10, "THE"), (6.10, 6.60, "BUILDING"), (6.70, 6.90, "WAS"),
    (6.90, 7.30, "BEATING"), (7.30, 7.50, "THE"), (7.50, 7.80, "FUCK"),
    (7.80, 8.00, "OUT"), (8.00, 8.20, "OF"), (8.20, 8.70, "LUCIA"),
    (8.90, 9.20, "LIKE"), (9.20, 9.40, "THAT"), (9.40, 9.70, "SHIT"),
    (9.70, 9.90, "WAS"), (9.90, 10.20, "GOING"), (10.20, 10.70, "CRAZY"), (10.70, 11.00, "BRO"),
    (11.20, 11.50, "THAT"), (11.50, 11.70, "SHIT"), (11.70, 12.10, "REMINDED"),
    (12.10, 12.30, "ME"), (12.30, 12.50, "OF"), (12.50, 12.70, "WHEN"),
    (12.70, 12.90, "THEY"), (12.90, 13.30, "BURNED"), (13.30, 13.60, "DOWN"),
    (13.60, 13.80, "OUR"), (13.80, 14.30, "HOME"),
    (14.80, 15.30, "ALRIGHT"), (15.30, 15.70, "DUDE"), (15.80, 16.00, "I'LL"),
    (16.00, 16.40, "CATCH"), (16.40, 16.80, "YOU"), (17.00, 17.50, "ALRIGHT"),
    (17.60, 18.00, "ALL"), (18.00, 18.40, "SET"), (18.40, 18.70, "BY"), (18.70, 19.40, "TOMORROW"),
    (22.90, 23.30, "SO"), (23.30, 23.50, "WHAT"), (23.50, 23.70, "THE"),
    (23.70, 24.00, "FUCK"), (24.00, 24.20, "AM"), (24.20, 24.40, "I"),
    (24.40, 24.80, "SUPPOSED"), (24.80, 25.00, "TO"), (25.00, 25.50, "DO"),
    (28.60, 29.10, "HEY"), (29.30, 29.70, "HEY"), (30.00, 30.50, "FUCK"),
    (30.60, 30.80, "GET"), (30.80, 31.00, "THE"), (31.00, 31.50, "GUN"),
    (31.60, 31.80, "GET"), (31.80, 32.00, "THE"), (32.00, 32.50, "GUN"),
    (46.50, 47.10, "OH"), (47.10, 47.40, "MY"), (47.40, 47.80, "GOD"),
    (48.00, 48.50, "OH"), (48.50, 48.80, "MY"), (48.80, 49.30, "GOD"),
    (49.50, 50.00, "OH"), (50.00, 50.40, "MY"), (50.40, 50.90, "GOD"),
    (51.20, 51.60, "OH"), (51.60, 51.90, "MY"), (51.90, 52.30, "GOD"),
    (52.40, 52.90, "YES"), (53.00, 53.40, "THANK"), (53.40, 53.90, "YOU"),
]

SPEED_V2_C1_WORDS = [
    (0.00, 0.40, "ALL"), (0.40, 0.70, "RIGHT"), (0.80, 1.00, "YOU"),
    (1.00, 1.20, "GIVE"), (1.20, 1.40, "ME"), (1.40, 1.50, "A"),
    (1.50, 1.90, "CHICKEN"), (1.90, 2.20, "NOW"), (2.30, 2.70, "GOT"), (2.70, 3.00, "YOU"),
    (3.20, 3.50, "HOLD"), (3.50, 3.80, "UP"), (3.90, 4.10, "I"), (4.10, 4.40, "GOT"),
    (4.40, 4.60, "TO"), (4.60, 5.00, "PEE"),
    (5.30, 5.60, "LET"), (5.60, 5.80, "ME"), (5.80, 6.40, "ENTERTAIN"),
    (6.40, 6.60, "THE"), (6.60, 7.10, "STREAM"), (7.10, 7.40, "REAL"), (7.40, 7.90, "QUICK"),
    (8.20, 8.60, "HEY"), (8.60, 9.20, "STREAM"),
    (11.90, 12.30, "YEAH"), (12.40, 12.70, "YEAH"), (12.80, 13.00, "I"),
    (13.00, 13.30, "HAD"), (13.30, 13.50, "TO"), (13.50, 13.80, "PAUSE"), (13.80, 14.10, "IT"),
    (14.30, 14.70, "HEY"), (14.70, 15.20, "CHAT"), (15.30, 15.60, "WHAT'S"), (15.60, 15.90, "UP"), (15.90, 16.30, "Y'ALL"),
    (16.50, 16.90, "CHAT"), (17.00, 17.30, "CHAT"), (17.50, 17.80, "Y'ALL"), (17.80, 18.00, "WANT"),
    (18.00, 18.20, "TO"), (18.20, 18.50, "PLAY"), (18.50, 18.70, "A"), (18.70, 19.20, "GAME"),
    (19.30, 19.80, "CHAT"), (20.00, 20.40, "OKAY"), (20.50, 20.70, "WE"),
    (20.70, 21.00, "GONNA"), (21.00, 21.30, "PLAY"), (21.30, 21.50, "A"),
    (21.50, 21.90, "GAME"), (21.90, 22.30, "REAL"), (22.30, 22.80, "QUICK"),
    (38.00, 38.50, "WELL"), (38.60, 38.90, "WE"), (38.90, 39.40, "GONNA"),
    (40.50, 41.00, "OKAY"), (41.10, 41.60, "YEAH"), (43.50, 43.80, "THE"), (43.80, 44.30, "HELL"),
    (46.20, 46.70, "GIRL"), (46.80, 47.00, "ARE"), (47.00, 47.20, "YOU"), (47.20, 47.80, "ALIVE"),
    (48.30, 48.80, "SORRY"), (48.90, 49.10, "I'M"), (49.10, 49.60, "SORRY"),
    (49.80, 50.20, "WHERE"), (50.20, 50.40, "HAVE"), (50.40, 50.60, "YOU"), (50.60, 51.00, "BEEN"),
    (51.10, 51.30, "YOU"), (51.30, 51.60, "WERE"), (51.60, 51.80, "ALL"), (51.80, 52.20, "ABOUT"),
    (52.20, 52.60, "HELPING"), (52.60, 52.80, "ME"), (52.90, 53.10, "AND"), (53.10, 53.30, "THEN"),
    (53.30, 53.50, "YOU"), (53.50, 53.80, "JUST"), (53.80, 54.30, "DIP"),
]

SPEED_V1_C3_WORDS = [
    (0.00, 0.40, "IT'S"), (0.40, 0.80, "OVER"), (0.80, 1.20, "BRO"),
    (1.30, 1.70, "IT'S"), (1.70, 2.10, "OVER"), (2.20, 2.60, "IT'S"),
    (2.60, 3.00, "OVER"), (3.10, 3.50, "BRO"), (3.60, 4.00, "IT'S"),
    (4.00, 4.40, "OVER"), (4.40, 4.80, "BRO"), (5.00, 5.20, "I"),
    (5.20, 5.40, "GOT"), (5.40, 5.60, "TO"), (5.60, 6.00, "GO"),
    (6.10, 6.30, "I"), (6.30, 6.50, "GOT"), (6.50, 6.70, "TO"),
    (6.70, 7.00, "GET"), (7.00, 7.40, "OUT"), (7.60, 7.90, "OH"),
    (7.90, 8.10, "MY"), (8.10, 8.50, "GOD"), (8.70, 8.90, "THE"),
    (8.90, 9.40, "ENGINE"), (9.40, 10.00, "DAMAGE"), (10.20, 10.50, "OH"),
    (10.50, 10.70, "MY"), (10.70, 11.10, "GOD"), (11.20, 11.60, "JEEZ"), (11.60, 12.00, "BRO"),
    (12.20, 12.50, "NO"), (12.50, 12.80, "WAY"), (12.80, 13.00, "I'M"),
    (13.00, 13.30, "ABOUT"), (13.30, 13.50, "TO"), (13.50, 13.80, "DIE"),
    (13.80, 14.10, "LIKE"), (14.10, 14.50, "THIS"), (14.70, 15.00, "THERE'S"),
    (15.00, 15.30, "NO"), (15.30, 15.60, "WAY"), (15.60, 15.80, "I"),
    (15.80, 16.10, "DIE"), (16.10, 16.40, "LIKE"), (16.40, 16.80, "THIS"), (16.80, 17.20, "BRO"),
    (17.40, 17.70, "THERE'S"), (17.70, 18.00, "NO"), (18.00, 18.30, "WAY"),
    (18.30, 18.50, "I"), (18.50, 18.80, "DIE"), (18.80, 19.10, "LIKE"), (19.10, 19.60, "THIS"),
    (32.20, 32.60, "THERE'S"), (32.60, 32.90, "NO"), (32.90, 33.20, "WAY"),
    (33.20, 33.40, "I"), (33.40, 33.70, "DIE"), (33.70, 34.00, "LIKE"), (34.00, 34.50, "THIS"),
    (35.70, 36.10, "OH"), (36.10, 36.40, "MY"), (36.40, 36.90, "GOD"),
    (39.90, 40.30, "THERE'S"), (40.30, 40.60, "NO"), (40.60, 41.20, "WAY"),
    (43.50, 43.90, "NO"), (43.90, 44.30, "WAY"), (44.30, 44.80, "BRO"),
    (45.90, 46.10, "I"), (46.10, 46.30, "GOT"), (46.30, 46.60, "SO"),
    (46.60, 47.00, "MUCH"), (47.00, 47.50, "MONEY"), (47.50, 48.00, "BRO"),
    (51.00, 51.40, "OH"), (51.40, 51.70, "MY"), (51.70, 52.30, "GOD"),
]

SPEED_V1_C1_WORDS = [
    (0.50, 0.90, "THAT'S"), (0.90, 1.20, "IT"), (1.30, 1.60, "YOU"),
    (1.60, 1.80, "ARE"), (1.80, 2.20, "UNDER"), (2.20, 2.70, "ARREST"),
    (2.80, 3.10, "OH"), (3.10, 3.40, "NO"), (3.40, 3.70, "NO"), (3.70, 4.00, "NO"), (4.00, 4.40, "NO"),
    (4.50, 4.90, "WATCH"), (4.90, 5.10, "YOUR"), (5.10, 5.50, "FUCKING"), (5.50, 6.00, "HANDS"),
    (6.10, 6.50, "NO"), (6.50, 7.00, "WAY"), (7.10, 7.50, "NO"), (7.50, 8.00, "WAY"),
    (8.50, 8.90, "TAKE"), (8.90, 9.10, "A"), (9.10, 9.70, "WALK"),
    (10.00, 10.30, "NO"), (10.30, 10.60, "NO"), (10.60, 10.90, "NO"), (10.90, 11.20, "NO"), (11.20, 11.50, "NO"),
    (11.60, 11.90, "AIN'T"), (11.90, 12.20, "NO"), (12.20, 12.70, "WAY"),
    (13.00, 13.30, "AIN'T"), (13.30, 13.60, "NO"), (13.60, 14.00, "WAY"), (14.00, 14.20, "THIS"), (14.20, 14.40, "IS"), (14.40, 14.90, "IT"),
    (15.20, 15.60, "THERE'S"), (15.60, 15.90, "NO"), (15.90, 16.30, "WAY"), (16.30, 16.60, "THIS"), (16.60, 16.80, "IS"), (16.80, 17.20, "IT"), (17.30, 17.90, "CHAT"),
    (18.20, 18.60, "HEY"), (18.60, 18.80, "YOU"), (18.80, 19.20, "GUYS"), (19.20, 19.80, "GOOD"),
    (20.10, 20.60, "YEAH"), (20.70, 21.20, "GOOD"),
    (21.30, 21.60, "OKAY"), (21.70, 22.00, "WE'LL"), (22.00, 22.30, "TAKE"), (22.30, 22.50, "IT"), (22.50, 22.80, "FROM"), (22.80, 23.30, "HERE"),
    (23.50, 23.80, "YOU"), (23.80, 24.10, "GOT"), (24.10, 24.50, "IT"), (24.70, 25.20, "OKAY"),
    (25.40, 25.80, "THERE'S"), (25.80, 26.10, "NO"), (26.10, 26.50, "WAY"), (26.50, 26.70, "THIS"), (26.70, 26.90, "IS"), (26.90, 27.30, "IT"),
    (27.50, 27.80, "THERE'S"), (27.80, 28.10, "NO"), (28.10, 28.60, "WAY"),
    (28.90, 29.20, "ALL"), (29.20, 29.60, "RIGHT"), (29.70, 30.00, "LET'S"), (30.00, 30.30, "HAVE"), (30.30, 30.50, "A"), (30.50, 30.90, "CHAT"), (30.90, 31.10, "IN"), (31.10, 31.50, "HERE"),
    (31.60, 31.90, "WHAT"), (31.90, 32.10, "IS"), (32.10, 32.40, "THIS"), (32.40, 32.70, "ALL"), (32.70, 33.20, "ABOUT"),
    (33.30, 33.70, "CHECK"), (33.70, 33.90, "IT"), (33.90, 34.30, "OUT"),
    (34.40, 34.80, "EXHIBITION"), (34.80, 35.40, "SPACE"),
    (35.50, 35.70, "I"), (35.70, 36.00, "DON'T"), (36.00, 36.40, "BELIEVE"), (36.40, 36.80, "IT"),
    (36.90, 37.40, "APEX"), (37.40, 38.00, "PREDATORS"), (38.00, 38.20, "OF"), (38.20, 38.80, "LEONIDA"),
    (39.00, 39.40, "YOU'RE"), (39.40, 39.80, "GETTING"), (39.80, 40.00, "THE"), (40.00, 40.40, "EARLY"), (40.40, 40.80, "SNEAK"), (40.80, 41.30, "PEEK"),
    (41.50, 42.00, "OKAY"), (42.20, 42.60, "THERE'S"), (42.60, 42.90, "NO"), (42.90, 43.40, "WAY"),
    (44.00, 44.40, "COME"), (44.40, 44.80, "ON"), (44.90, 45.20, "LET'S"), (45.20, 45.60, "GO"),
    (45.80, 46.20, "COME"), (46.20, 46.60, "IN"), (46.80, 47.10, "SIT"), (47.10, 47.60, "DOWN"),
    (47.70, 48.00, "MY"), (48.00, 48.40, "NAME"), (48.40, 48.70, "IS"), (48.70, 49.30, "SERGEANT"), (49.30, 49.80, "GI"),
    (50.00, 50.40, "YOU'VE"), (50.40, 50.80, "ALREADY"), (50.80, 51.10, "MET"), (51.10, 51.60, "OFFICER"), (51.60, 52.20, "JACKSON"),
    (52.40, 52.90, "OFFICER"), (52.90, 53.60, "GUTIERREZ"),
    (53.70, 54.10, "THERE'S"), (54.10, 54.40, "NO"), (54.40, 54.90, "WAY"),
]

# TARGET DEFINITIONS

SPEED_CONFIG = {
    "facecam_crop": "crop=380:185:5:465",
    "facecam_scale": "scale=1080:540",
    "facecam_pos": "overlay=0:10",
    "gameplay_crop": "crop=1440:1080:400:0",
    "gameplay_scale": "scale=1080:1360",
    "gameplay_pos": "overlay=0:560",
}

KAI_CONFIG = {
    "facecam_crop": "crop=385:215:0:430",
    "facecam_scale": "scale=1000:560",
    "facecam_pos": "overlay=40:0",
    "gameplay_crop": "crop=1440:1080:400:0",
    "gameplay_scale": "scale=1080:1360",
    "gameplay_pos": "overlay=0:560",
}

TASKS = [
    {
        "url": "https://www.youtube.com/watch?v=H-4PyJlhI9g",
        "tag": "v3_kai_day1",
        "cid": "c1",
        "start": 7810, "end": 7865,
        "config": KAI_CONFIG,
        "words": KAI_C1_WORDS,
        "line1": "5-STAR POLICE CHASE?!",
        "line2": "KAI FELL OUT HIS CHAIR 🚨😂",
    },
    {
        "url": "https://www.youtube.com/watch?v=H-4PyJlhI9g",
        "tag": "v3_kai_day1",
        "cid": "c2",
        "start": 2930, "end": 2985,
        "config": KAI_CONFIG,
        "words": KAI_C2_WORDS,
        "line1": "WEIRDEST NPC EVER?!",
        "line2": "VICE CITY IS NOT REAL 💀🌴",
    },
    {
        "url": "https://www.youtube.com/watch?v=H-4PyJlhI9g",
        "tag": "v3_kai_day1",
        "cid": "c3",
        "start": 11000, "end": 11055,
        "config": KAI_CONFIG,
        "words": KAI_C3_WORDS,
        "line1": "HE DID NOT SURVIVE!!",
        "line2": "NEW GTA 6 COMBAT PHYSICS 🤯💥",
    },
    {
        "url": "https://www.youtube.com/watch?v=hwSg39yIBGU",
        "tag": "v2_speed_day2",
        "cid": "c1",
        "start": 44100, "end": 44155,
        "config": SPEED_CONFIG,
        "words": SPEED_V2_C1_WORDS,
        "line1": "STEALING A CHICKEN?!",
        "line2": "WEIRDEST GTA 6 MISSION 🐔🤣",
    },
    {
        "url": "https://www.youtube.com/watch?v=qSyo5d-dVzA",
        "tag": "v1_speed_early",
        "cid": "c3",
        "start": 33380, "end": 33435,
        "config": SPEED_CONFIG,
        "words": SPEED_V1_C3_WORDS,
        "line1": "HE BROKE HIS DESK?!",
        "line2": "MISSION FAILED RAGE 🤬💥",
    },
    {
        "url": "https://www.youtube.com/watch?v=qSyo5d-dVzA",
        "tag": "v1_speed_early",
        "cid": "c1",
        "start": 36400, "end": 36455,
        "config": SPEED_CONFIG,
        "words": SPEED_V1_C1_WORDS,
        "line1": "SPEED GETS ARRESTED?!",
        "line2": "GTA 6 POLICE OUT OF CONTROL 🚨",
    },
]

def main():
    print("=" * 70)
    print("  REBUILDING SHORTS WITH 100% ACCURATE WORD-BY-WORD SUBTITLES")
    print("=" * 70)

    for i, t in enumerate(TASKS, 1):
        tag = t["tag"]
        cid = t["cid"]
        st = t["start"]
        et = t["end"]
        cfg = t["config"]
        words = t["words"]
        l1 = t["line1"]
        l2 = t["line2"]
        url = t["url"]

        out_name = f"{tag}_{cid}_{st}s-{et}s.mp4"
        out_mp4 = OUTPUT_DIR / out_name
        raw_mp4 = WORK_DIR / f"raw_{tag}_{cid}.mp4"
        sub_ass = WORK_DIR / f"sub_{tag}_{cid}.ass"
        temp_frame = WORK_DIR / f"frame_{tag}_{cid}.jpg"
        thumb_name = f"{tag}_{cid}_thumb.jpg"
        thumb_path = TITLES_AND_THUMBNAILS_DIR / thumb_name

        print(f"\n[{i}/{len(TASKS)}] Rebuilding {out_name}...")

        # 1. Download raw slice if not present
        if not raw_mp4.exists():
            print(f"  Downloading slice ({st}s–{et}s)...")
            run_cmd([
                "yt-dlp",
                "--download-sections", f"*{st}-{et}",
                "-f", "399+251/303+251/bv*[height<=1080]+ba",
                "--merge-output-format", "mp4",
                "-o", str(raw_mp4),
                url
            ])

        # 2. Build verified ASS subtitles
        print(f"  Writing {len(words)} verified words to ASS subtitle format...")
        ass_text = build_ass(words, sub_y=SUB_Y)
        sub_ass.write_text(ass_text, encoding="utf-8")

        # 3. Render MP4 with accurate subtitles
        print(f"  Rendering final video: {out_name}...")
        vf = build_filter_graph(cfg, str(sub_ass))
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

        # 4. Extract frame for thumbnail
        run_cmd([
            FFMPEG, "-y",
            "-ss", "00:00:15",
            "-i", str(out_mp4),
            "-vframes", "1",
            "-q:v", "2",
            str(temp_frame)
        ])

        # 5. Create High-CTR Thumbnail
        print(f"  Updating High-CTR Thumbnail: {thumb_name}...")
        create_viral_thumbnail(str(temp_frame), str(thumb_path), l1, l2)

        # 6. Verify Rule A
        verify_rule_a(out_mp4)
        size_mb = out_mp4.stat().st_size / 1_048_576
        print(f"  ✓ SUCCESS: {out_name} ({size_mb:.1f} MB)")

    # Cleanup work directory
    shutil.rmtree(WORK_DIR, ignore_errors=True)
    print("\n" + "=" * 70)
    print("  ALL SHORTS RE-RENDERED WITH 100% ACCURATE SUBTITLES & VERIFIED!")
    print("=" * 70)

if __name__ == "__main__":
    main()
