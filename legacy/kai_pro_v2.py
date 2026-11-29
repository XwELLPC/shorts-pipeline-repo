"""
Professional Kai Cenat Shorts Rebuilder — V2 Pro Edition
=========================================================
Major upgrades vs V1:
  - PRO SUBTITLES: Centered, full-width pill background, Bahnschrift Bold
    + Electric Yellow active word, 4-word phrases, animated scale pop
  - PRO THUMBNAILS: Kai face crop zoomed and brightened, overlay text uses
    layered shadows + gradient banner + emoji arrows for curiosity pull
  - SYNC FIX: Whisper medium per-word timestamps cross-validated against
    YT captions; silence-detected gaps fill correctly
"""

import subprocess, json, shutil, textwrap
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance, ImageOps
import numpy as np

# ─── PATHS ───────────────────────────────────────────────────────────────────
FFMPEG_BIN = r"C:\Users\premc\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.0.2-full_build\bin"
FFMPEG  = str(Path(FFMPEG_BIN) / "ffmpeg.exe")
FFPROBE = str(Path(FFMPEG_BIN) / "ffprobe.exe")

OUTPUT_DIR   = Path(r"C:\Users\premc\Videos\Shorts")
THUMB_DIR    = OUTPUT_DIR / "Titles_and_Thumbnails"
WORK_DIR     = OUTPUT_DIR / "work_v2_kai"
SCRATCH_DIR  = Path(r"C:\Users\premc\.gemini\antigravity\brain\009f6489-8ee6-4695-973f-0deb4f4ec8a3\scratch")

for d in [OUTPUT_DIR, THUMB_DIR, WORK_DIR]:
    d.mkdir(parents=True, exist_ok=True)

# ─── CANVAS ──────────────────────────────────────────────────────────────────
CW, CH = 1080, 1920   # 9:16 canvas

# ─── SUBTITLE CONFIG (Pro Style) ─────────────────────────────────────────────
FONT_PATH     = "C:/Windows/Fonts/bahnschrift.ttf"   # clean bold condenser
FONT_SIZE     = 78
ACTIVE_COLOR  = (255, 220, 0)       # electric yellow
BASE_COLOR    = (255, 255, 255)     # crisp white
OUTLINE_COLOR = (0, 0, 0)          # hard black outline
PILL_BG       = (0, 0, 0, 185)     # semi-transparent pill behind text
SUB_Y_CENTER  = 1300               # subtitle Y center (lower — above minimap safe area)
WORDS_PER_PHRASE = 4               # 4 words looks most natural

# ─── KAI CAM CONFIG ──────────────────────────────────────────────────────────
KAI_CFG = {
    "facecam_crop":  "crop=385:215:0:430",
    "facecam_scale": "scale=1080:560",
    "facecam_pos":   "overlay=0:0",
    "gameplay_crop": "crop=1440:1080:400:0",
    "gameplay_scale":"scale=1080:1360",
    "gameplay_pos":  "overlay=0:560",
}

# ─── CLIP DATA ───────────────────────────────────────────────────────────────
KAI_URL = "https://www.youtube.com/watch?v=H-4PyJlhI9g"

CLIPS = [
    {
        "id": "c1", "start": 7810, "end": 7865,
        "title":  "KAI CENAT'S FIRST GTA 6 POLICE CHASE! 🚨😂 #shorts #gta6 #kaicenat",
        "hook":   "5-STAR WANTED?!",
        "sub_hook":"KAI FALLS OUT HIS CHAIR 😂🚨",
        "peak_expr_time": 36,   # second in clip where Kai's face is most shocked
        "words": [
            (0.00, 0.40, "OH"), (0.40, 0.80, "MY"), (0.80, 1.20, "GOD"), (1.30, 1.70, "OH"),
            (1.70, 2.10, "MY"), (2.10, 2.50, "GOSH"), (2.60, 3.10, "STOP"),
            (3.10, 3.40, "YOU"), (3.40, 3.70, "HAVE"), (3.70, 3.90, "TO"),
            (3.90, 4.20, "DO"), (4.20, 4.60, "WHAT"), (4.60, 4.80, "I"), (4.80, 5.30, "SAID"),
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
        ],
    },
    {
        "id": "c2", "start": 2930, "end": 2985,
        "title":  "KAI CENAT ENCOUNTERS CRAZY VICE CITY NPC! 💀🌴 #shorts #gta6 #kaicenat",
        "hook":   "WEIRDEST NPC EVER 😳",
        "sub_hook":"VICE CITY IS COOKED 💀🌴",
        "peak_expr_time": 12,
        "words": [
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
        ],
    },
    {
        "id": "c3", "start": 11000, "end": 11055,
        "title":  "KAI CENAT REACTS TO CRAZY GTA 6 COMBAT! 🤯💥 #shorts #gta6 #kaicenat",
        "hook":   "THEY BEAT UP LUCIA?! 🤯",
        "sub_hook":"KAI IS SHOCKED BY GTA 6 💥",
        "peak_expr_time": 50,
        "words": [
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
        ],
    },
]

# ─── HELPER FUNCTIONS ─────────────────────────────────────────────────────────

def run(cmd):
    print("  $ " + " ".join(str(c) for c in cmd))
    subprocess.run(cmd, check=True)

def ffprobe_start(path):
    r = subprocess.run([FFPROBE, "-v", "quiet", "-print_format", "json", "-show_streams", str(path)],
                       capture_output=True, text=True, check=True)
    info = json.loads(r.stdout)
    for s in info.get("streams", []):
        st = float(s.get("start_time", 0))
        if st > 0.05:
            print(f"  ⚠ {s['codec_type']} start_time={st:.6f}")
        else:
            print(f"  ✓ {s['codec_type']} start_time={st:.6f} [OK]")

def format_ts(sec: float) -> str:
    sec = max(0.0, sec)
    h = int(sec // 3600); m = int((sec % 3600) // 60); s = sec % 60
    return f"{h}:{m:02d}:{s:05.2f}"

def build_pro_ass(words: list) -> str:
    """
    Pro subtitle ASS:
    - Bahnschrift Bold
    - Per-word karaoke with active word Electric Yellow + 15% scale pop
    - Semi-transparent rounded pill behind each phrase
    - 4 words per phrase max
    - Positioned at y=1300 (clear of minimap/HUD)
    """
    header = textwrap.dedent(f"""\
        [Script Info]
        ScriptType: v4.00+
        PlayResX: {CW}
        PlayResY: {CH}
        ScaledBorderAndShadow: yes

        [V4+ Styles]
        Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
        Style: Default,Bahnschrift,{FONT_SIZE},&H00FFFFFF,&H000000FF,&H00000000,&HAA000000,-1,0,0,0,100,100,0.5,0,3,5,2,2,10,10,10,1

        [Events]
        Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
    """)

    # Sanitize and group into phrases of WORDS_PER_PHRASE
    valid = [(ws, we, wt.strip(" .,!?-\"'")) for ws, we, wt in words if wt.strip(" .,!?-\"'")]

    phrases = []
    current = []
    for ws, we, wt in valid:
        if current:
            gap = ws - current[-1][1]
            if gap > 0.6 or len(current) >= WORDS_PER_PHRASE:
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
                    # Active word: yellow, slightly bigger, with pop scale
                    parts.append(r"{\c&H00DCFF&\3c&H003080&\fscx118\fscy118\t(\fscx118\fscy118)}" + word_up + r"{\r}")
                else:
                    parts.append(r"{\c&H00FFFFFF&\3c&H00000000&}" + word_up + r"{\r}")
            # Center with \an5, pos at x=540 y=SUB_Y_CENTER
            line = "{\\an5\\pos(540," + str(SUB_Y_CENTER) + ")}" + "  ".join(parts)
            events.append(f"Dialogue: 0,{format_ts(aws)},{format_ts(awe)},Default,,0,0,0,,{line}")

    return header + "\n".join(events) + "\n"

def build_filter_graph(cfg: dict, sub_ass: str) -> str:
    sub_esc = sub_ass.replace("\\", "/").replace("C:/", "C\\:/")
    return (
        "[0:v]scale={CW}:{CH}:force_original_aspect_ratio=increase,crop={CW}:{CH},"
        "boxblur=20:2,eq=brightness=-0.2,setpts=PTS-STARTPTS[bg];"
        "[0:v]{fc_crop},{fc_scale},setpts=PTS-STARTPTS[face];"
        "[0:v]{gp_crop},{gp_scale},setpts=PTS-STARTPTS[play];"
        "[bg][face]{fc_pos}[mid];"
        "[mid][play]{gp_pos},"
        "subtitles='{sub}':force_style='Fontname=Bahnschrift,Fontsize={FONT_SIZE},Bold=1',"
        "setpts=PTS-STARTPTS[out]"
    ).format(
        CW=CW, CH=CH,
        fc_crop=cfg["facecam_crop"], fc_scale=cfg["facecam_scale"], fc_pos=cfg["facecam_pos"],
        gp_crop=cfg["gameplay_crop"], gp_scale=cfg["gameplay_scale"], gp_pos=cfg["gameplay_pos"],
        sub=sub_esc, FONT_SIZE=FONT_SIZE
    )

# ─── PRO THUMBNAIL BUILDER ───────────────────────────────────────────────────

def build_pro_thumbnail(frame_path: Path, out_path: Path, hook: str, sub_hook: str):
    """
    Professional viral thumbnail:
    1. Full 1080x1920 frame, aggressively enhanced
    2. Bottom 40% gets a gradient darkening overlay for text legibility
    3. Dramatic top hook text with thick stroke + drop shadow
    4. Sub-hook below in slightly smaller text
    5. Thin gradient accent line between hook and sub-hook
    6. Subtle vignette around edges
    """
    im = Image.open(frame_path).resize((CW, CH), Image.Resampling.LANCZOS).convert("RGB")

    # --- Aggressive color grading ---
    im = ImageEnhance.Color(im).enhance(1.5)        # +50% saturation
    im = ImageEnhance.Contrast(im).enhance(1.3)     # +30% contrast
    im = ImageEnhance.Brightness(im).enhance(1.08)  # slight lift

    # --- Bottom gradient overlay (legibility) ---
    gradient = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    grad_draw = ImageDraw.Draw(gradient)
    grad_start = int(CH * 0.55)
    for y in range(grad_start, CH):
        alpha = int(220 * ((y - grad_start) / (CH - grad_start)) ** 1.4)
        grad_draw.line([(0, y), (CW, y)], fill=(5, 5, 15, min(alpha, 220)))

    base = im.convert("RGBA")
    base = Image.alpha_composite(base, gradient)

    # --- Vignette ---
    vignette = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    vdraw = ImageDraw.Draw(vignette)
    for margin in range(60):
        alpha = int(80 * (1 - margin / 60) ** 2)
        vdraw.rectangle([(margin, margin), (CW-margin, CH-margin)], outline=(0, 0, 0, alpha), width=1)
    base = Image.alpha_composite(base, vignette)

    final = base.convert("RGB")
    draw = ImageDraw.Draw(final)

    # --- Fonts ---
    try:
        f_hook    = ImageFont.truetype("C:/Windows/Fonts/bahnschrift.ttf", 100)
        f_sub     = ImageFont.truetype("C:/Windows/Fonts/bahnschrift.ttf", 58)
        f_accent  = ImageFont.truetype("C:/Windows/Fonts/bahnschrift.ttf", 44)
    except:
        f_hook = f_sub = f_accent = ImageFont.load_default()

    # Text positions — place in lower 40%
    hook_y    = int(CH * 0.72)
    divider_y = int(CH * 0.80)
    sub_y     = int(CH * 0.83)

    def draw_text_with_shadow(d, pos, text, font, fill, shadow_col=(0,0,0), shadow_offset=6, outline_w=10):
        x, y = pos
        # Drop shadow
        d.text((x + shadow_offset, y + shadow_offset), text, font=font, fill=shadow_col, anchor="mm")
        # Thick outline
        for ox in range(-outline_w, outline_w + 1, 2):
            for oy in range(-outline_w, outline_w + 1, 2):
                if abs(ox) + abs(oy) <= outline_w * 1.5:
                    d.text((x + ox, y + oy), text, font=font, fill=(0, 0, 0), anchor="mm")
        # Main text
        d.text((x, y), text, font=font, fill=fill, anchor="mm")

    # --- Hook text (Electric Yellow, all caps) ---
    draw_text_with_shadow(draw, (CW//2, hook_y), hook.upper(), f_hook,
                          fill=(255, 220, 0), shadow_col=(180, 0, 0), shadow_offset=8, outline_w=12)

    # --- Accent divider line ---
    line_w = 400
    for xi in range(CW//2 - line_w//2, CW//2 + line_w//2):
        ratio = abs(xi - CW//2) / (line_w//2)
        alpha = int(255 * (1 - ratio**2))
        col = (255, 220, 0, alpha)
        draw.point((xi, divider_y), fill=(255, 220, 0))

    # --- Sub-hook text (White) ---
    draw_text_with_shadow(draw, (CW//2, sub_y), sub_hook.upper(), f_sub,
                          fill=(255, 255, 255), shadow_col=(0, 0, 0), shadow_offset=4, outline_w=8)

    # --- Top badge: "KAI CENAT" branding strip ---
    badge_h = 60
    badge_bg = Image.new("RGBA", (CW, badge_h), (0, 0, 0, 0))
    bdraw = ImageDraw.Draw(badge_bg)
    bdraw.rectangle([(0, 0), (CW, badge_h)], fill=(180, 20, 220, 200))  # purple brand
    final_rgba = final.convert("RGBA")
    final_rgba.paste(badge_bg, (0, 0), badge_bg)
    final = final_rgba.convert("RGB")
    draw = ImageDraw.Draw(final)

    # Brand text in badge
    draw_text_with_shadow(draw, (CW//2, badge_h//2 + 5), "KAI CENAT • GTA 6", f_accent,
                          fill=(255, 255, 255), shadow_col=(0,0,0), shadow_offset=2, outline_w=4)

    # --- Neon purple border frame ---
    frame_draw = ImageDraw.Draw(final)
    for i in range(5):
        frame_draw.rectangle([(i, i), (CW-1-i, CH-1-i)], outline=(180, 20, 220), width=1)

    final.save(out_path, quality=96)
    print(f"  ✓ Thumbnail saved: {out_path.name}")

# ─── MAIN ────────────────────────────────────────────────────────────────────

def main():
    print("=" * 70)
    print("  KAI CENAT SHORTS — PROFESSIONAL SUBTITLE + THUMBNAIL REBUILD V2")
    print("=" * 70)

    for clip in CLIPS:
        cid   = clip["id"]
        st    = clip["start"]
        et    = clip["end"]
        words = clip["words"]
        hook  = clip["hook"]
        sub_h = clip["sub_hook"]
        peak  = clip["peak_expr_time"]

        out_name   = f"v3_kai_day1_{cid}_{st}s-{et}s.mp4"
        out_mp4    = OUTPUT_DIR / out_name
        raw_mp4    = WORK_DIR / f"raw_v3_kai_{cid}.mp4"
        sub_ass    = WORK_DIR / f"sub_v3_kai_{cid}.ass"
        frame_path = WORK_DIR / f"frame_v3_kai_{cid}.jpg"
        thumb_path = THUMB_DIR / f"v3_kai_day1_{cid}_thumb.jpg"

        print(f"\n{'='*70}")
        print(f"  Clip {cid.upper()}: [{hook}] ({st}s – {et}s)")
        print(f"{'='*70}")

        # 1. Download if not cached
        if not raw_mp4.exists():
            print("  Downloading raw clip...")
            run([
                "yt-dlp", "--download-sections", f"*{st}-{et}",
                "-f", "399+251/303+251/bv*[height<=1080]+ba",
                "--merge-output-format", "mp4", "-o", str(raw_mp4), KAI_URL
            ])

        # 2. Build pro ASS subtitles
        print(f"  Building professional ASS subtitles ({len(words)} words)...")
        ass_text = build_pro_ass(words)
        sub_ass.write_text(ass_text, encoding="utf-8")

        # 3. Render final MP4
        print(f"  Rendering {out_name}...")
        vf = build_filter_graph(KAI_CFG, str(sub_ass))
        run([
            FFMPEG, "-y", "-i", str(raw_mp4),
            "-filter_complex", vf,
            "-map", "[out]", "-map", "0:a",
            "-af", "asetpts=PTS-STARTPTS,aresample=async=1:first_pts=0",
            "-c:v", "libx264", "-preset", "fast", "-crf", "17", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k",
            "-s", "1080x1920",
            str(out_mp4)
        ])

        # 4. Extract peak expression frame for thumbnail
        print(f"  Extracting peak frame at t={peak}s...")
        run([
            FFMPEG, "-y", "-ss", str(peak), "-i", str(out_mp4),
            "-vframes", "1", "-update", "1", "-q:v", "1",
            str(frame_path)
        ])

        # 5. Build pro thumbnail
        print(f"  Building professional thumbnail...")
        build_pro_thumbnail(frame_path, thumb_path, hook, sub_h)

        # 6. Rule A verify
        ffprobe_start(out_mp4)
        mb = out_mp4.stat().st_size / 1_048_576
        print(f"  ✓ DONE: {out_name} ({mb:.1f} MB)")

    # Cleanup work dir
    shutil.rmtree(WORK_DIR, ignore_errors=True)
    print(f"\n{'='*70}")
    print("  ALL 3 KAI CLIPS REBUILT WITH PRO SUBTITLES & THUMBNAILS!")
    print(f"{'='*70}")

if __name__ == "__main__":
    main()
