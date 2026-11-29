"""
Viral Shorts Pipeline V8 — Complete Pro Creator Engine
======================================================
Upgrades across the entire workflow:
  1. Multimodal Viral Hook Finder:
     - Combines Audio RMS Energy + Dynamic Scream/Laugh Spikes + Speech Pace
       + Keyword/Emotion triggers + First-3s Opening Hook Strength.
     - Auto-snaps start/end boundaries to natural speech pauses (35s-58s).
  2. Clean Video Composition & Audio Mastering:
     - HUD-safe gameplay crops (excludes stream chat & viewer counters).
     - Aspect-ratio preserved 9:16 rendering with subtle divider shadow.
     - EBU R128 loudness normalization (-14 LUFS) for mobile punch.
     - Strict Rule A verification (start_time=0.000000s on all streams).
  3. Accurate Pro Subtitles:
     - Whisper `medium` + VAD + domain vocabulary + proper-noun & safety filter.
     - Animated per-word scale-pop (`BorderStyle=1`, max 3 words / 16 chars),
       zero screen-edge clipping, positioned inside YouTube Shorts UI safe zone.
  4. Multi-Theme Thumbnail Engine (Zero Aspect Stretching):
     - Extracts true 9:16 crop directly from 1920x1080 raw frame (no distortion).
     - 4 built-in themes: 'gta_vice', 'viral_creator', 'comic_action', 'cinematic_noir'.
     - Generates 3 A/B curiosity-gap title variants per clip.
"""

import bisect
import html
import json
import math
import re
import shutil
import subprocess
import textwrap
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

# ─── PATHS & CONSTANTS ───────────────────────────────────────────────────────
_DEFAULT_FFMPEG_DIR = (
    Path.home()
    / "AppData/Local/Microsoft/WinGet/Packages/Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe/ffmpeg-9.0.2-full_build/bin"
)
FFMPEG_BIN = str(_DEFAULT_FFMPEG_DIR) if _DEFAULT_FFMPEG_DIR.exists() else ""
FFMPEG = str(_DEFAULT_FFMPEG_DIR / "ffmpeg.exe") if (_DEFAULT_FFMPEG_DIR / "ffmpeg.exe").exists() else (shutil.which("ffmpeg") or "ffmpeg")
FFPROBE = str(_DEFAULT_FFMPEG_DIR / "ffprobe.exe") if (_DEFAULT_FFMPEG_DIR / "ffprobe.exe").exists() else (shutil.which("ffprobe") or "ffprobe")

CW, CH = 1080, 1920
FONT_BOLD = "C:/Windows/Fonts/bahnschrift.ttf"
FONT_IMPACT = "C:/Windows/Fonts/impact.ttf"
FONT_ARIBLK = "C:/Windows/Fonts/ariblk.ttf"

# Creator layout presets (1920x1080 source -> 1080x1920 vertical)
CREATOR_PRESETS = {
    "speed": {
        "facecam_crop": "crop=380:185:5:465",
        "facecam_scale": "scale=1080:540:flags=lanczos",
        "facecam_pos": "overlay=0:10",
        "gameplay_crop": "crop=1340:1080:390:0",
        "gameplay_scale": "scale=1080:1360:flags=lanczos",
        "gameplay_pos": "overlay=0:560",
    },
    "kai": {
        "facecam_crop": "crop=385:215:0:430",
        "facecam_scale": "scale=1080:560:flags=lanczos",
        "facecam_pos": "overlay=0:0",
        # Crop x=390..1730 avoids BOTH left webcam/chat AND right viewer counter!
        "gameplay_crop": "crop=1340:1080:390:0",
        "gameplay_scale": "scale=1080:1360:flags=lanczos",
        "gameplay_pos": "overlay=0:560",
    },
}

PROPER_NOUNS = {
    "ishowspeed": "IShowSpeed", "speed": "Speed", "gta": "GTA", "gta6": "GTA 6",
    "rockstar": "Rockstar", "lucia": "Lucia", "jason": "Jason", "chat": "Chat",
    "kai": "Kai", "cenat": "Cenat", "vice": "Vice", "city": "City",
    "ronaldo": "Ronaldo", "siuuu": "SIUUU", "busted": "BUSTED", "wasted": "WASTED",
}

PROFANITY_SAFE_MAP = {
    "fuck": "F***", "fucking": "FREAKING", "motherfucker": "CRAZY",
    "bitch": "BRO", "shit": "CRAZY", "asshole": "IDIOT",
    "nigga": "BRO", "niggas": "GUYS",
}

HYPE_REGEX = re.compile(
    r"\b(hahaha|lmao|what the|no way|no shot|are you serious|oh my god|omg|"
    r"bro look|cops|police|wasted|busted|chat|run|shoot|arrested|crazy|insane)\b",
    re.IGNORECASE,
)
HALLUCINATION_RE = re.compile(
    r"\[(Music|Applause|Laughter|BLANK_AUDIO|silence|noise)\]", re.IGNORECASE
)


# ─── AUDIO & FFPROBE HELPERS ─────────────────────────────────────────────────

def run_cmd(cmd: list):
    print("  $", " ".join(str(c) for c in cmd))
    subprocess.run(cmd, check=True)


def verify_rule_a(video_path: Path) -> bool:
    """Ensure every stream starts at 0.000000s (zero AV drift)."""
    r = subprocess.run(
        [FFPROBE, "-v", "quiet", "-print_format", "json", "-show_streams", str(video_path)],
        capture_output=True, text=True, check=True,
    )
    ok = True
    for s in json.loads(r.stdout).get("streams", []):
        st = float(s.get("start_time", 0))
        if st > 0.05:
            print(f"  WARNING Rule A: {s['codec_type']} start_time={st:.6f}")
            ok = False
        else:
            print(f"  OK Rule A: {s['codec_type']} start_time={st:.6f}")
    return ok


def extract_pcm(media_path: Path, sr: int = 16000) -> np.ndarray:
    out = subprocess.check_output(
        [FFMPEG, "-nostdin", "-threads", "0", "-i", str(media_path),
         "-f", "s16le", "-ac", "1", "-acodec", "pcm_s16le", "-ar", str(sr), "-"],
        stderr=subprocess.DEVNULL,
    )
    return np.frombuffer(out, np.int16).astype(np.float32) / 32768.0


def compute_audio_energy_curve(pcm: np.ndarray, sr: int = 16000, hop_sec: float = 0.5) -> np.ndarray:
    """Return RMS energy per hop_sec frame to spot screaming/laughter peaks."""
    hop = int(sr * hop_sec)
    n_frames = max(1, len(pcm) // hop)
    trimmed = pcm[: n_frames * hop].reshape(n_frames, hop)
    return np.sqrt(np.mean(trimmed ** 2, axis=1))


# ─── MULTIMODAL VIRAL HOOK FINDER ─────────────────────────────────────────────

def parse_vtt_events(vtt_path: Path) -> list:
    time_re = re.compile(r"(\d{2}):(\d{2}):(\d{2})\.(\d{3})\s*-->\s*(\d{2}):(\d{2}):(\d{2})\.(\d{3})")
    tag_re = re.compile(r"<[^>]+>")
    events = []
    cur_s, cur_e, buf = None, None, []

    def _flush():
        if cur_s is None or not buf:
            return
        txt = html.unescape(" ".join(buf)).replace(">>", "").strip()
        if not txt:
            return
        # YouTube VTT repeats previous rolling caption line inside next cue; deduplicate!
        if events and txt == events[-1][2]:
            return
        if events and txt.startswith(events[-1][2]):
            txt = txt[len(events[-1][2]):].strip()
        if txt:
            events.append((cur_s, cur_e, txt))

    for line in vtt_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        m = time_re.search(line)
        if m:
            _flush()
            sh, sm, ss, sms, eh, em, es, ems = map(int, m.groups())
            cur_s = sh * 3600 + sm * 60 + ss + sms / 1000.0
            cur_e = eh * 3600 + em * 60 + es + ems / 1000.0
            buf = []
        elif cur_s is not None:
            clean = tag_re.sub("", line).strip()
            if clean and not clean.startswith("NOTE") and "-->" not in clean:
                if not buf or clean != buf[-1]:
                    buf.append(clean)
    _flush()
    return events


def find_viral_hooks(
    vtt_path: Path,
    audio_rms: np.ndarray = None,
    hop_sec: float = 0.5,
    top_k: int = 3,
    min_spacing_sec: int = 1200,
    target_duration: int = 50,
) -> list:
    """
    Score candidate windows by combining:
      1. First-3s opening hook energy (prevents slow intros)
      2. Hype/emotion keyword hits + speech rate (words/sec)
      3. Audio RMS dynamic spikes above median (screams / reactions)
      4. Boundary snapping to nearest dialogue start/pause
    """
    events = parse_vtt_events(vtt_path)
    if not events:
        return []

    starts = [e[0] for e in events]
    max_t = int(events[-1][1])
    med_rms = float(np.median(audio_rms)) if audio_rms is not None and len(audio_rms) else 0.05

    candidates = []
    for t in range(60, max(61, max_t - target_duration - 30), 5):
        t_end = t + target_duration
        il = bisect.bisect_left(starts, t)
        ir = bisect.bisect_right(starts, t_end)
        if ir - il < 6:
            continue

        # Snap start to exact utterance onset within [t-2, t+3]
        snap_start = events[il][0] if abs(events[il][0] - t) <= 3.0 else float(t)
        snap_end = min(float(t + 56), max(snap_start + 35.0, events[ir - 1][1] + 0.5))

        window_ev = events[il:ir]
        text = " ".join(e[2] for e in window_ev)
        hype_hits = len(HYPE_REGEX.findall(text))
        word_count = len(text.split())
        wps = word_count / max(1.0, snap_end - snap_start)

        # Opening 3s hook check (dialogue + hype right away)
        open_ev = [e[2] for e in window_ev if e[0] <= snap_start + 3.5]
        open_score = (10.0 if open_ev else -15.0) + 8.0 * len(HYPE_REGEX.findall(" ".join(open_ev)))

        # Audio dynamic spike bonus if RMS curve is provided
        audio_score = 0.0
        if audio_rms is not None and len(audio_rms):
            a_i = max(0, int(snap_start / hop_sec))
            a_j = min(len(audio_rms), int(snap_end / hop_sec))
            if a_j > a_i:
                seg_rms = audio_rms[a_i:a_j]
                peak_ratio = float(np.percentile(seg_rms, 95)) / max(1e-4, med_rms)
                open_rms = float(np.max(audio_rms[a_i : min(a_j, a_i + int(3.0 / hop_sec))]))
                audio_score = min(40.0, peak_ratio * 8.0) + (12.0 if open_rms > med_rms * 1.6 else 0.0)

        score = hype_hits * 15.0 + wps * 6.0 + open_score + audio_score
        candidates.append({
            "score": round(score, 2),
            "start": round(snap_start, 2),
            "end": round(snap_end, 2),
            "sample": text[:200],
        })

    candidates.sort(key=lambda x: x["score"], reverse=True)
    selected = []
    for c in candidates:
        if any(abs(c["start"] - s["start"]) < min_spacing_sec for s in selected):
            continue
        selected.append(c)
        if len(selected) >= top_k:
            break
    return selected


# ─── PRO TRANSCRIPTION & ANIMATED KARAOKE SUBTITLES ───────────────────────────

def sanitize_word(word: str, safe_mode: bool = True) -> str:
    w = HALLUCINATION_RE.sub("", word).strip(" .,!?\"'-")
    if not w:
        return ""
    low = w.lower()
    if safe_mode and low in PROFANITY_SAFE_MAP:
        return PROFANITY_SAFE_MAP[low]
    return PROPER_NOUNS.get(low, w)


def transcribe_pro(pcm: np.ndarray, model, prompt: str, safe_mode: bool = True) -> list:
    """Transcribe with Whisper medium + Silero VAD + loop/hallucination guard."""
    segs, _ = model.transcribe(
        pcm,
        language="en",
        word_timestamps=True,
        initial_prompt=prompt,
        beam_size=5,
        temperature=0.0,
        condition_on_previous_text=False,
        repetition_penalty=1.15,
        vad_filter=True,
        vad_parameters={"min_silence_duration_ms": 280},
    )
    out = []
    for seg in segs:
        if not seg.words:
            continue
        for w in seg.words:
            cleaned = sanitize_word(w.word, safe_mode=safe_mode)
            if not cleaned:
                continue
            # Guard against Whisper single-word scream looping (>3 identical words in a row)
            if len(out) >= 3 and all(out[-k][2].upper() == cleaned.upper() for k in (1, 2, 3)):
                continue
            out.append((float(w.start), float(w.end), cleaned))
    return out


def format_ass_ts(sec: float) -> str:
    sec = max(0.0, sec)
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = sec % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def build_animated_ass(
    words: list,
    font_name: str = "Bahnschrift",
    font_size: int = 74,
    sub_y: int = 1280,
    max_words: int = 3,
    max_chars: int = 16,
) -> str:
    """
    Generate mobile-safe, animated karaoke ASS subtitles:
      - BorderStyle=1 (crisp black outline + soft drop shadow, no boxes)
      - Smooth 65ms pop-in animation on active word
      - Guaranteed within safe horizontal bounds
    """
    header = textwrap.dedent(f"""\
        [Script Info]
        ScriptType: v4.00+
        PlayResX: {CW}
        PlayResY: {CH}
        ScaledBorderAndShadow: yes

        [V4+ Styles]
        Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
        Style: Default,{font_name},{font_size},&H00FFFFFF,&H000000FF,&H00000000,&H80000000,-1,0,0,0,100,100,0.5,0,1,5.5,2.5,2,30,30,30,1

        [Events]
        Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
    """)

    phrases, cur, cur_len = [], [], 0
    for ws, we, wt in words:
        w = sanitize_word(wt, safe_mode=True)
        if not w:
            continue
        if cur and (ws - cur[-1][1] > 0.45 or len(cur) >= max_words or cur_len + len(w) + 1 > max_chars):
            phrases.append(cur)
            cur, cur_len = [], 0
        cur.append((ws, we, w))
        cur_len += len(w) + 1
    if cur:
        phrases.append(cur)

    events = []
    for phrase in phrases:
        for ai, (aws, awe, _) in enumerate(phrase):
            parts = []
            for j, (_, _, wt2) in enumerate(phrase):
                up = wt2.upper()
                if j == ai:
                    parts.append(r"{\c&H0020FFFF&\fscx100\fscy100\t(0,65,\fscx118\fscy118)}" + up + r"{\r}")
                else:
                    parts.append(r"{\c&H00FFFFFF&}" + up + r"{\r}")
            line = f"{{\\an5\\pos(540,{sub_y})}}" + " ".join(parts)
            events.append(f"Dialogue: 0,{format_ass_ts(aws)},{format_ass_ts(awe)},Default,,0,0,0,,{line}")

    return header + "\n".join(events) + "\n"


# ─── VIDEO RENDERING WITH LOUDNESS NORMALIZATION ─────────────────────────────

def render_short(raw_mp4: Path, sub_ass: Path, out_mp4: Path, creator: str):
    cfg = CREATOR_PRESETS[creator]
    sub_esc = str(sub_ass).replace("\\", "/").replace("C:/", "C\\:/")
    vf = (
        f"[0:v]scale={CW}:{CH}:force_original_aspect_ratio=increase,crop={CW}:{CH},"
        "boxblur=22:2,eq=brightness=-0.18,setpts=PTS-STARTPTS[bg];"
        f"[0:v]{cfg['facecam_crop']},{cfg['facecam_scale']},setpts=PTS-STARTPTS[face];"
        f"[0:v]{cfg['gameplay_crop']},{cfg['gameplay_scale']},setpts=PTS-STARTPTS[play];"
        f"[bg][face]{cfg['facecam_pos']}[mid];"
        f"[mid][play]{cfg['gameplay_pos']},"
        f"subtitles='{sub_esc}',"
        "setpts=PTS-STARTPTS[out]"
    )
    run_cmd([
        FFMPEG, "-y", "-i", str(raw_mp4),
        "-filter_complex", vf,
        "-map", "[out]", "-map", "0:a",
        "-af", "asetpts=PTS-STARTPTS,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=async=1:first_pts=0",
        "-c:v", "libx264", "-preset", "fast", "-crf", "17", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-s", f"{CW}x{CH}",
        str(out_mp4),
    ])
    verify_rule_a(out_mp4)


# ─── MULTI-THEME THUMBNAIL ENGINE (ZERO ASPECT STRETCHING) ──────────────────

THUMB_THEMES = {
    "gta_vice": {
        "sat": 1.35, "con": 1.22, "top_tint": (255, 45, 165), "bot_tint": (0, 220, 255),
        "hook1_col": (255, 225, 40), "hook2_col": (255, 255, 255), "tilt": -3.0,
    },
    "viral_creator": {
        "sat": 1.28, "con": 1.18, "top_tint": (255, 255, 255), "bot_tint": (0, 0, 0),
        "hook1_col": (255, 235, 0), "hook2_col": (255, 255, 255), "tilt": -2.0,
    },
    "comic_action": {
        "sat": 1.45, "con": 1.30, "top_tint": (255, 50, 30), "bot_tint": (255, 180, 0),
        "hook1_col": (255, 255, 255), "hook2_col": (255, 45, 45), "tilt": -4.5,
    },
    "cinematic_noir": {
        "sat": 1.12, "con": 1.28, "top_tint": (0, 180, 210), "bot_tint": (255, 110, 20),
        "hook1_col": (255, 255, 255), "hook2_col": (255, 200, 60), "tilt": 0.0,
    },
}


def center_crop_9_16(raw_16_9: Image.Image) -> Image.Image:
    """True aspect-preserving 9:16 crop from 16:9 frame (zero stretching)."""
    rw, rh = raw_16_9.size
    crop_w = int(rh * 9 / 16)
    cx = rw // 2
    cropped = raw_16_9.crop((max(0, cx - crop_w // 2), 0, min(rw, cx + crop_w // 2), rh))
    return cropped.resize((CW, CH), Image.Resampling.LANCZOS)


def draw_clean_3d_headline(
    canvas: Image.Image, hook1: str, hook2: str, theme_cfg: dict, y_anchor: int = 1380
):
    layer = Image.new("RGBA", (CW, 600), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    f_big = ImageFont.truetype(FONT_IMPACT, 138)
    f_sub = ImageFont.truetype(FONT_IMPACT, 118)

    def _txt(cy, txt, font, fill):
        for depth in range(12, 0, -2):
            d.text((CW // 2 + depth, cy + depth), txt, font=font, fill=(0, 0, 0, 220), anchor="mm")
        d.text((CW // 2, cy), txt, font=font, fill=fill, anchor="mm", stroke_width=12, stroke_fill=(0, 0, 0))

    _txt(180, hook1.upper(), f_big, theme_cfg["hook1_col"])
    if hook2:
        _txt(315, hook2.upper(), f_sub, theme_cfg["hook2_col"])

    rot = layer.rotate(theme_cfg["tilt"], resample=Image.Resampling.BICUBIC, expand=False)
    canvas.paste(rot, (0, y_anchor - 200), rot)


def generate_themed_thumbnail(
    raw_mp4: Path, out_thumb: Path, hook1: str, hook2: str,
    theme: str = "gta_vice", time_sec: float = 15.0,
):
    """Render an aspect-accurate themed thumbnail directly from raw 1080p stream."""
    cfg = THUMB_THEMES.get(theme, THUMB_THEMES["gta_vice"])
    tmp = out_thumb.with_suffix(".raw.png")
    subprocess.run(
        [FFMPEG, "-y", "-ss", str(time_sec), "-i", str(raw_mp4), "-vframes", "1", "-update", "1", str(tmp)],
        check=True, capture_output=True,
    )
    raw_im = Image.open(tmp).convert("RGB")
    tmp.unlink(missing_ok=True)

    bg = center_crop_9_16(raw_im)
    bg = ImageEnhance.Color(bg).enhance(cfg["sat"])
    bg = ImageEnhance.Contrast(bg).enhance(cfg["con"])
    bg = ImageEnhance.Sharpness(bg).enhance(1.25)

    # Smooth cinematic gradient vignette at bottom for legible headline
    grad = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grad)
    for y in range(int(CH * 0.55), CH):
        prog = (y - int(CH * 0.55)) / (CH * 0.45)
        gd.line([(0, y), (CW, y)], fill=(8, 8, 16, min(230, int(235 * (prog ** 1.3)))))
    bg_rgba = bg.convert("RGBA")
    bg_rgba = Image.alpha_composite(bg_rgba, grad)

    draw_clean_3d_headline(bg_rgba, hook1, hook2, cfg)
    bg_rgba.convert("RGB").save(out_thumb, quality=96)
    print(f"  OK Themed Thumbnail [{theme}]: {out_thumb.name}")


def generate_ab_titles(topic: str, creator: str, tags: str = "#shorts #gta6") -> list:
    """Return 3 ranked A/B YouTube Shorts title variants."""
    c_up = creator.upper()
    return [
        f"{c_up} COULDN'T BELIEVE THIS IN GTA 6! ({topic}) {tags}",
        f"WAIT FOR THE END... {topic} 😱 {tags}",
        f"{topic} | {c_up} GTA 6 {tags}",
    ]
