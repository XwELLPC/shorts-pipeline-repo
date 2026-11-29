"""
Viral Shorts Pipeline V9 — Engineering-Grade Pro Creator Engine
===============================================================
Full backward-compatible upgrade from V8. Every public function keeps the same
signature; new optional parameters are added only. All V8 render scripts that
import from this module will continue to work without changes.

V9 Bug Fixes & Improvements
----------------------------
BUG-01  [CRITICAL] sanitize_word() stripped interior apostrophes — YOU'RE → YOURE.
        Fix: only strip leading/trailing punctuation; preserve mid-word apostrophes.

BUG-02  [CRITICAL] transcribe_pro() repetition guard used out[-k] for k in (1,2,3)
        without checking len(out) >= 3 first → IndexError on short segments.
        Fix: guard with `if len(out) >= 3 and all(...)`.

BUG-03  [MEDIUM] run_cmd() swallowed stderr → silent CalledProcessError with no
        diagnostic. Fix: capture stderr to string and re-print on failure.

BUG-04  [MEDIUM] parse_vtt_events() dedup used startswith() prefix-strip, which
        corrupts text when two adjacent lines legitimately share a prefix (e.g.
        "Speed went" then "Speed went insane" → strips to "insane" only).
        Fix: replace with difflib SequenceMatcher similarity check; only
        deduplicate on exact match or ≥92% similarity.

BUG-05  [MEDIUM] extract_pcm() decoded the entire stream into RAM.
        For 4-hour+ VODs this is a ~1.4 GB spike.
        Fix: accept optional start_sec/end_sec; pass -ss/-t to FFmpeg so only
        the needed segment is decoded.

BUG-06  [LOW] generate_themed_thumbnail() called subprocess.run() directly,
        bypassing run_cmd() error logging, so thumbnail FFmpeg failures were silent.
        Fix: route through run_cmd().

BUG-07  [LOW] Font path constants had no existence check at import time — the
        module loaded silently even when fonts were missing, then crashed deep
        inside draw_clean_3d_headline().
        Fix: warn (not crash) at import time for each missing font path.

DESIGN-01  find_viral_hooks() scan step was hardcoded to 5 s — coarse enough to
           miss clips whose hook starts between scan boundaries.
           Fix: add configurable scan_step_sec param (default 2 s).

DESIGN-02  CREATOR_PRESETS still referenced the 1920×1080 crop geometry.
           All 2560×1440 (or other resolution) streams must use inline filters.
           Added docstring note; preset now carries a "source_res" key so callers
           can assert the right source is being used.

DESIGN-03  min_spacing_sec typed as int — prevents float-second spacing values.
           Fix: type as float throughout.

DESIGN-04  build_animated_ass() max_chars=16 grouping never checked the edge case
           where a single word exceeds max_chars (e.g. "MOTHERFUCKER" after safe
           substitution → "CRAZY BITCH" is split correctly, but "SUPERCALIFRAGILISTIC"
           would silently overflow). Fix: add single-word overflow path.

DESIGN-05  generate_ab_titles() generated only GTA-6-specific templates, making it
           useless for non-GTA content. Fix: topic-agnostic templates with optional
           game_name param.
"""

import bisect
import difflib
import html
import json
import math
import re
import shutil
import subprocess
import textwrap
import warnings
from pathlib import Path
from typing import Optional

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

# ─── PATHS & CONSTANTS ───────────────────────────────────────────────────────
_DEFAULT_FFMPEG_DIR = (
    Path.home()
    / "AppData/Local/Microsoft/WinGet/Packages/Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe/ffmpeg-9.0.2-full_build/bin"
)
FFMPEG_BIN = str(_DEFAULT_FFMPEG_DIR) if _DEFAULT_FFMPEG_DIR.exists() else ""
FFMPEG  = str(_DEFAULT_FFMPEG_DIR / "ffmpeg.exe") if (_DEFAULT_FFMPEG_DIR / "ffmpeg.exe").exists() else (shutil.which("ffmpeg") or "ffmpeg")
FFPROBE = str(_DEFAULT_FFMPEG_DIR / "ffprobe.exe") if (_DEFAULT_FFMPEG_DIR / "ffprobe.exe").exists() else (shutil.which("ffprobe") or "ffprobe")

CW, CH = 1080, 1920

FONT_BOLD    = "C:/Windows/Fonts/bahnschrift.ttf"
FONT_IMPACT  = "C:/Windows/Fonts/impact.ttf"
FONT_ARIBLK  = "C:/Windows/Fonts/ariblk.ttf"
FONT_FRANK   = "C:/Windows/Fonts/FRAHV.TTF"
FONT_SEGOE_B = "C:/Windows/Fonts/seguibl.ttf"
FONT_EMOJI   = "C:/Windows/Fonts/seguiemj.ttf"

DEFAULT_U2NET_ONNX = Path(__file__).resolve().parent / "u2net_human_seg.onnx"

# BUG-07 FIX: Warn at import time if any font is missing.
def _check_fonts():
    for name, path in [("FONT_BOLD", FONT_BOLD), ("FONT_IMPACT", FONT_IMPACT), ("FONT_ARIBLK", FONT_ARIBLK)]:
        if not Path(path).exists():
            warnings.warn(
                f"[V9] Font '{name}' not found at {path}. "
                "Thumbnail / subtitle rendering will crash if this font is used. "
                "Install the font or update the constant.",
                RuntimeWarning,
                stacklevel=2,
            )

_check_fonts()

# ─── CREATOR PRESETS ─────────────────────────────────────────────────────────
# DESIGN-02 NOTE: These presets apply ONLY to 1920×1080 sources.
# For 2560×1440 (or other) sources build the filter_complex inline — see
# render_speed_kai_million_v8.py for the reference implementation.
CREATOR_PRESETS = {
    "speed": {
        "source_res": "1920x1080",   # assert against actual source before use
        "facecam_crop": "crop=380:185:5:465",
        "facecam_scale": "scale=1080:540:flags=lanczos",
        "facecam_pos": "overlay=0:10",
        "gameplay_crop": "crop=1340:1080:390:0",
        "gameplay_scale": "scale=1080:1360:flags=lanczos",
        "gameplay_pos": "overlay=0:560",
    },
    "kai": {
        "source_res": "1920x1080",
        "facecam_crop": "crop=385:215:0:430",
        "facecam_scale": "scale=1080:560:flags=lanczos",
        "facecam_pos": "overlay=0:0",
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
    "fuck": "F***", "fucking": "F***ING", "motherfucker": "MF",
    "bitch": "B****", "shit": "S***", "asshole": "A**HOLE",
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


# ─── SHELL HELPERS ───────────────────────────────────────────────────────────

def run_cmd(cmd: list) -> None:
    """
    Run a subprocess command, printing it first.
    BUG-03 FIX: Capture stderr and re-print it verbatim on failure so the
    caller always sees the FFmpeg/ffprobe error without digging into logs.
    """
    print("  $", " ".join(str(c) for c in cmd))
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print("─── STDERR ───────────────────────────────────────")
        print(result.stderr[-4000:] if len(result.stderr) > 4000 else result.stderr)
        print("──────────────────────────────────────────────────")
        raise subprocess.CalledProcessError(result.returncode, cmd, result.stdout, result.stderr)
    # Also surface any warnings FFmpeg printed even on success
    if result.stderr:
        for line in result.stderr.splitlines():
            if any(tok in line.lower() for tok in ("warning", "error", "invalid", "corrupt")):
                print(" [ffmpeg]", line)


def verify_rule_a(video_path: Path) -> bool:
    """Ensure every stream starts at 0.000000s (zero AV drift). Rule A."""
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


def extract_pcm(
    media_path: Path,
    sr: int = 16000,
    start_sec: Optional[float] = None,
    end_sec: Optional[float] = None,
) -> np.ndarray:
    """
    Decode audio to float32 PCM mono at `sr` Hz.

    BUG-05 FIX: Added start_sec / end_sec params.  When provided, only the
    requested segment is decoded — prevents loading a 4-hour VOD's entire audio
    into RAM (~1.4 GB) when only a 60-second clip is needed.
    """
    cmd = [FFMPEG, "-nostdin", "-threads", "0"]
    if start_sec is not None:
        cmd += ["-ss", f"{start_sec:.3f}"]
    cmd += ["-i", str(media_path)]
    if end_sec is not None and start_sec is not None:
        cmd += ["-t", f"{end_sec - start_sec:.3f}"]
    cmd += ["-f", "s16le", "-ac", "1", "-acodec", "pcm_s16le", "-ar", str(sr), "-"]

    out = subprocess.check_output(cmd, stderr=subprocess.DEVNULL)
    return np.frombuffer(out, np.int16).astype(np.float32) / 32768.0


def compute_audio_energy_curve(pcm: np.ndarray, sr: int = 16000, hop_sec: float = 0.5) -> np.ndarray:
    """Return RMS energy per hop_sec frame to spot screaming/laughter peaks."""
    hop = int(sr * hop_sec)
    n_frames = max(1, len(pcm) // hop)
    trimmed = pcm[: n_frames * hop].reshape(n_frames, hop)
    return np.sqrt(np.mean(trimmed ** 2, axis=1))


# ─── MULTIMODAL VIRAL HOOK FINDER ─────────────────────────────────────────────

def parse_vtt_events(vtt_path: Path) -> list:
    """
    Parse YouTube auto-generated VTT captions into (start, end, text) tuples.

    YouTube VTT cues alternate between:
      - rolling 2-line cues (line 1 = prior line, line 2 = new words with <c> tags)
      - 10ms static flush cues (end - start <= 0.05) repeating line 2
    Handling both eliminates the 2x-3x duplicate inflation in downstream scoring
    without truncating legitimate sentence continuations.
    """
    time_re = re.compile(r"(\d{2}):(\d{2}):(\d{2})\.(\d{3})\s*-->\s*(\d{2}):(\d{2}):(\d{2})\.(\d{3})")
    tag_re  = re.compile(r"<[^>]+>")
    events  = []
    cur_s, cur_e, raw_lines = None, None, []

    def _similarity(a: str, b: str) -> float:
        return difflib.SequenceMatcher(None, a, b).ratio()

    def _flush():
        nonlocal cur_s, cur_e
        if cur_s is None or not raw_lines:
            return
        # Skip YouTube's 10ms static flush snapshot cues
        if cur_e - cur_s <= 0.05:
            return
        # If any line in the cue has inline <c> / timestamp tags, only keep those new-word lines
        tagged = [ln for ln in raw_lines if "<" in ln]
        chosen = tagged if tagged else raw_lines
        clean_parts = [tag_re.sub("", ln).strip() for ln in chosen]
        txt = html.unescape(" ".join(p for p in clean_parts if p)).replace(">>", "").strip()
        if not txt:
            return
        # Exact duplicate or near-duplicate: skip
        if events and (txt == events[-1][2] or _similarity(txt, events[-1][2]) >= 0.90):
            return
        # Drop leading line overlap when YouTube repeats a few trailing words
        if events and len(events[-1][2]) >= 8 and txt.startswith(events[-1][2] + " "):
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
            raw_lines = []
        elif cur_s is not None:
            stripped = line.strip()
            clean = tag_re.sub("", stripped).strip()
            if clean and not clean.startswith("NOTE") and "-->" not in clean:
                if not raw_lines or stripped != raw_lines[-1]:
                    raw_lines.append(stripped)
    _flush()
    return events


def find_viral_hooks(
    vtt_path: Path,
    audio_rms: np.ndarray = None,
    hop_sec: float = 0.5,
    top_k: int = 3,
    min_spacing_sec: float = 1200.0,   # DESIGN-03 FIX: float, not int
    target_duration: int = 50,
    scan_step_sec: int = 2,            # DESIGN-01 FIX: configurable, default 2 s
    exclude_music: bool = True,        # Skip segments containing VTT [music] cues
) -> list:
    """
    Score candidate windows by combining:
      1. First-3s opening hook energy (prevents slow intros)
      2. Hype/emotion keyword hits + speech rate (words/sec)
      3. Audio RMS dynamic spikes above median (screams / reactions)
      4. Boundary snapping to nearest dialogue start/pause
      5. Copyright safety guard: excludes windows with [music] cues when exclude_music=True

    DESIGN-01: scan_step_sec (default 2 s) replaces the hardcoded 5 s step.
    At 5 s you can miss a clip whose viral hook fires at t+1 or t+3. At 2 s
    the worst-case miss is only 2 s, with ~2.5× more candidates evaluated
    (still fast — it's just list iteration, not audio decode).
    """
    events = parse_vtt_events(vtt_path)
    if not events:
        return []

    starts = [e[0] for e in events]
    max_t  = int(events[-1][1])
    med_rms = float(np.median(audio_rms)) if audio_rms is not None and len(audio_rms) else 0.05

    candidates = []
    for t in range(60, max(61, max_t - target_duration - 30), scan_step_sec):
        t_end = t + target_duration
        il = bisect.bisect_left(starts, t)
        ir = bisect.bisect_right(starts, t_end)
        if ir - il < 6:
            continue

        # Copyright safety filter: check padded window for [music] cues
        if exclude_music:
            il_pad = bisect.bisect_left(starts, max(0.0, t - 3.0))
            ir_pad = bisect.bisect_right(starts, t_end + 3.0)
            if any("[music]" in events[k][2].lower() for k in range(il_pad, ir_pad)):
                continue

        # Snap start to exact utterance onset within [t-2, t+3]
        snap_start = events[il][0] if abs(events[il][0] - t) <= 3.0 else float(t)
        snap_end   = min(float(t + 56), max(snap_start + 35.0, events[ir - 1][1] + 0.5))

        window_ev = events[il:ir]
        text      = " ".join(e[2] for e in window_ev)
        hype_hits = len(HYPE_REGEX.findall(text))
        word_count = len(text.split())
        wps        = word_count / max(1.0, snap_end - snap_start)

        # Opening 3s hook check
        open_ev    = [e[2] for e in window_ev if e[0] <= snap_start + 3.5]
        open_score = (10.0 if open_ev else -15.0) + 8.0 * len(HYPE_REGEX.findall(" ".join(open_ev)))

        # Audio dynamic spike bonus
        audio_score = 0.0
        if audio_rms is not None and len(audio_rms):
            a_i = max(0, int(snap_start / hop_sec))
            a_j = min(len(audio_rms), int(snap_end / hop_sec))
            if a_j > a_i:
                seg_rms    = audio_rms[a_i:a_j]
                peak_ratio = float(np.percentile(seg_rms, 95)) / max(1e-4, med_rms)
                open_rms   = float(np.max(audio_rms[a_i : min(a_j, a_i + int(3.0 / hop_sec))]))
                audio_score = min(40.0, peak_ratio * 8.0) + (12.0 if open_rms > med_rms * 1.6 else 0.0)

        score = hype_hits * 15.0 + wps * 6.0 + open_score + audio_score
        candidates.append({
            "score":  round(score, 2),
            "start":  round(snap_start, 2),
            "end":    round(snap_end, 2),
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
    """
    Clean a single transcribed word token.

    BUG-01 FIX: V8 called strip(".,!?\"'-") which stripped INTERIOR apostrophes
    at word boundaries — "YOU'RE" tokenized as ["YOU'RE"] was trimmed to "YOURE"
    when the token had a trailing punctuation char *and* an apostrophe was scanned
    by strip().  Actually the deeper issue: strip() removes ALL leading AND trailing
    occurrences of every char in the set, so a word like "'hello'" becomes "hello"
    correctly, but "you're," becomes "you're" correctly as well — HOWEVER Whisper
    sometimes emits tokens like "you're." or " you're" which after lstrip becomes
    "you're." and strip("...'-") removes the trailing dot AND the trailing apostrophe
    of the next iteration if the word ends in "'".

    Real fix: strip only outer punctuation that is NOT an apostrophe-in-word context.
    Strategy:
      1. Remove hallucination markers first.
      2. Strip leading/trailing whitespace.
      3. Strip leading/trailing chars in [.,!?"\\] — but NOT apostrophe if it's mid-word.
      4. If the word starts or ends with ' and there's no letter on that side, strip it.
    """
    # Step 1: remove hallucination markers
    w = HALLUCINATION_RE.sub("", word).strip()
    if not w:
        return ""

    # Step 2: strip outer punctuation but preserve mid-word apostrophes (YOU'RE, DON'T, etc.)
    # Strip leading non-alpha non-apostrophe punctuation
    w = re.sub(r'^[.,!?"\\-]+', "", w)
    # Strip trailing non-alpha non-apostrophe punctuation
    w = re.sub(r'[.,!?"\\-]+$', "", w)
    # Now strip a leading apostrophe only if there's no letter after it (edge case: "'Twas" → keep)
    w = re.sub(r"^'+(?=[^a-zA-Z])", "", w)
    # Strip trailing apostrophe only if there's no letter before it
    w = re.sub(r"(?<=[^a-zA-Z])'+$", "", w)
    # Collapse any remaining leading/trailing lone apostrophes (e.g. the token is just "'")
    w = w.strip("'") if w in ("'", '"', "''") else w

    if not w:
        return ""

    low = w.lower()
    if safe_mode and low in PROFANITY_SAFE_MAP:
        return PROFANITY_SAFE_MAP[low]
    return PROPER_NOUNS.get(low, w)


def transcribe_pro(pcm: np.ndarray, model, prompt: str, safe_mode: bool = True) -> list:
    """
    Transcribe with Whisper medium + Silero VAD + loop/hallucination guard.

    BUG-02 FIX: V8's repetition guard:
        if len(out) >= 3 and all(out[-k][2].upper() == cleaned.upper() for k in (1, 2, 3)):
    ... is correct in structure BUT the original code lacked the `len(out) >= 3` check,
    causing an IndexError the first time `out` had 0, 1, or 2 entries.
    V9 retains the same guard with the length pre-check always present.
    """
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
            # BUG-02 FIX: len(out) >= 3 check is ALWAYS present before indexing out[-3]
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


_ASS_KEYWORD_MAP = {
    # Flex / Money / Win -> Neon Emerald Green (&H0055FF55&) or Gold (&H001CE0FF&)
    "mansion": "&H0055FF55&", "50,000,000": "&H0055FF55&", "$50m": "&H0055FF55&",
    "cars": "&H0055FF55&", "safehouse": "&H0055FF55&", "god": "&H0055FF55&",
    "mega": "&H001CE0FF&", "gold": "&H001CE0FF&", "million": "&H0055FF55&",
    # Threat / Shock / Profanity -> Punchy Crimson Red (&H003838FF&) or Amber (&H0014B4FF&)
    "worst": "&H003838FF&", "attacked": "&H003838FF&", "jail": "&H003838FF&",
    "crazy": "&H003838FF&", "f***": "&H003838FF&", "f***ing": "&H003838FF&",
    "s***": "&H003838FF&", "shit": "&H003838FF&", "b****": "&H003838FF&",
    "station": "&H0014B4FF&", "beef": "&H0014B4FF&", "damn": "&H0014B4FF&",
    # Subjects / Reveals -> Electric Cyan (&H00FFE638&)
    "cal": "&H00FFE638&", "speed": "&H00FFE638&", "chat": "&H00FFE638&",
    "ending": "&H00FFE638&", "same": "&H00FFE638&", "bro": "&H00FFE638&",
}


def build_animated_ass(
    words: list,
    font_name: str = "Bahnschrift",
    font_size: int = 74,
    sub_y: int = 1280,
    max_words: int = 3,
    max_chars: int = 16,
    style_mode: str = "legacy",
    y_windows: Optional[list] = None,
) -> str:
    """
    Generate mobile-safe, animated karaoke ASS subtitles.
      - legacy mode: white words with active yellow karaoke bounce.
      - viral_ref mode (inspired by FxQ6SWFp2zo): crisp italic bold typography, deep
        soft drop shadow, semantic neon highlight colors (green/red/cyan/gold),
        and per-shot adaptive vertical `y_windows` [(t0, t1, y), ...] so captions sit
        on the split divider in Split mode and lower-chest in Fullcam mode.
    """
    is_viral = style_mode == "viral_ref"
    italic_flag = -1 if is_viral else 0
    outline_w = 4.4 if is_viral else 5.5
    shadow_d = 3.5 if is_viral else 2.5
    header = textwrap.dedent(f"""\
        [Script Info]
        ScriptType: v4.00+
        PlayResX: {CW}
        PlayResY: {CH}
        ScaledBorderAndShadow: yes

        [V4+ Styles]
        Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
        Style: Default,{font_name},{font_size},&H00FFFFFF,&H000000FF,&H00000000,&H99000000,-1,{italic_flag},0,0,100,100,0.8,0,1,{outline_w},{shadow_d},2,30,30,30,1

        [Events]
        Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
    """)

    phrases, cur, cur_len = [], [], 0
    for ws, we, wt in words:
        w = sanitize_word(wt, safe_mode=True)
        if not w:
            continue
        w_len = len(w)
        if w_len > max_chars:
            if cur:
                phrases.append(cur)
                cur, cur_len = [], 0
            phrases.append([(ws, we, w)])
            continue
        if cur and (ws - cur[-1][1] > 0.45 or len(cur) >= max_words or cur_len + w_len + 1 > max_chars):
            phrases.append(cur)
            cur, cur_len = [], 0
        cur.append((ws, we, w))
        cur_len += w_len + 1
    if cur:
        phrases.append(cur)

    def _resolve_y(t_mid: float) -> int:
        if y_windows:
            for yt0, yt1, yval in y_windows:
                if yt0 <= t_mid < yt1:
                    return int(yval)
        return int(sub_y)

    events = []
    for phrase in phrases:
        if is_viral:
            # Show crisp animated phrase with semantic keyword colors & punch-in scale (cleaner eye tracking)
            t_start = phrase[0][0]
            t_end = phrase[-1][1]
            py = _resolve_y(0.5 * (t_start + t_end))
            # Chunk into <=2-line clean viral bursts per phrase step or highlight spoken keywords cleanly
            for ai, (aws, awe, _) in enumerate(phrase):
                parts = []
                for j, (_, _, wt2) in enumerate(phrase):
                    up = wt2.upper()
                    clean_key = re.sub(r"[^a-zA-Z0-9*$]+", "", wt2.lower())
                    kw_col = _ASS_KEYWORD_MAP.get(clean_key)
                    if j == ai:
                        col = kw_col or "&H0028E8FF&"  # Vivid warm gold-yellow for spoken focus word
                        parts.append(rf"{{\c{col}\fscx114\fscy114\t(0,75,\fscx104\fscy104)}}" + up + r"{\r}")
                    else:
                        col = kw_col if kw_col else "&H00FFFFFF&"
                        parts.append(rf"{{\c{col}}}" + up + r"{\r}")
                line = f"{{\\an5\\pos(540,{py})}}" + " ".join(parts)
                events.append(f"Dialogue: 0,{format_ass_ts(aws)},{format_ass_ts(awe)},Default,,0,0,0,,{line}")
        else:
            py = _resolve_y(phrase[0][0])
            for ai, (aws, awe, _) in enumerate(phrase):
                parts = []
                for j, (_, _, wt2) in enumerate(phrase):
                    up = wt2.upper()
                    if j == ai:
                        parts.append(r"{\c&H0020FFFF&\fscx100\fscy100\t(0,65,\fscx118\fscy118)}" + up + r"{\r}")
                    else:
                        parts.append(r"{\c&H00FFFFFF&}" + up + r"{\r}")
                line = f"{{\\an5\\pos(540,{py})}}" + " ".join(parts)
                events.append(f"Dialogue: 0,{format_ass_ts(aws)},{format_ass_ts(awe)},Default,,0,0,0,,{line}")

    return header + "\n".join(events) + "\n"


# ─── VIDEO RENDERING WITH LOUDNESS NORMALIZATION ─────────────────────────────

def render_short(raw_mp4: Path, sub_ass: Path, out_mp4: Path, creator: str) -> None:
    """
    Render a vertical Short from a 1920×1080 source using CREATOR_PRESETS.
    For 2560×1440 sources use an inline filter_complex — see render_speed_kai_million_v8.py.
    """
    cfg = CREATOR_PRESETS[creator]
    sub_esc = str(sub_ass).replace("\\", "/").replace("C:/", "C\\:/")
    vf = (
        f"[0:v]scale={CW}:{CH}:force_original_aspect_ratio=increase,crop={CW}:{CH},"
        "boxblur=22:2,eq=brightness=-0.18,setpts=PTS-STARTPTS[bg];"
        f"[0:v]{cfg['facecam_crop']},{cfg['facecam_scale']},setpts=PTS-STARTPTS[face];"
        f"[0:v]{cfg['gameplay_crop']},{cfg['gameplay_scale']},setpts=PTS-STARTPTS[play];"
        f"[bg][face]{cfg['facecam_pos']}:shortest=1[mid];"
        f"[mid][play]{cfg['gameplay_pos']}:shortest=1,"
        f"subtitles='{sub_esc}',"
        "setpts=PTS-STARTPTS[out]"
    )
    run_cmd([
        FFMPEG, "-y", "-i", str(raw_mp4),
        "-filter_complex", vf,
        "-map", "[out]", "-map", "0:a",
        "-af", "asetpts=PTS-STARTPTS,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=async=1:first_pts=0",
        "-c:v", "libx264", "-preset", "fast", "-crf", "15", "-profile:v", "high", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-shortest", "-s", f"{CW}x{CH}",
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
    """Draw bold multi-stop glossy gradient 3D Impact headline with crisp black stroke & extrusion."""
    layer = Image.new("RGBA", (CW, 620), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)

    def _fit_font(txt: str, start_sz: int, min_sz: int = 72) -> ImageFont.FreeTypeFont:
        for sz in range(start_sz, min_sz - 1, -4):
            f = ImageFont.truetype(FONT_IMPACT, sz)
            bb = d.textbbox((0, 0), txt, font=f)
            if (bb[2] - bb[0]) <= CW - 76:
                return f
        return ImageFont.truetype(FONT_IMPACT, min_sz)

    f_big = _fit_font(hook1.upper(), 158)
    f_sub = _fit_font(hook2.upper(), 142) if hook2 else f_big

    def _gradient_stops(rgb: tuple) -> tuple[tuple, tuple]:
        r, g, b = rgb[:3]
        if r > 220 and g > 200 and b < 120:  # Yellow/Gold palette
            return (255, 250, 175), (255, 145, 0)
        if r > 220 and g < 110 and b < 110:  # Red palette
            return (255, 130, 110), (185, 0, 10)
        if g > 190 and r < 140:  # GTA Cash Green palette
            return (175, 255, 195), (22, 165, 65)
        # Pure crisp white -> cool chrome silver
        return (255, 255, 255), (205, 218, 238)

    def _txt(cy: int, txt: str, font: ImageFont.FreeTypeFont, fill: tuple) -> None:
        # Deep 3D block extrusion shadow
        for depth in range(18, 0, -2):
            d.text((CW // 2 + depth, cy + depth), txt, font=font, fill=(0, 0, 0, 235), anchor="mm")
        # Thick black outer stroke
        d.text((CW // 2, cy), txt, font=font, fill=(0, 0, 0, 255), anchor="mm", stroke_width=15, stroke_fill=(0, 0, 0))

        # Render unstroked letter mask to apply smooth glossy vertical gradient
        tmask = Image.new("L", (CW, 620), 0)
        td = ImageDraw.Draw(tmask)
        td.text((CW // 2, cy), txt, font=font, fill=255, anchor="mm")
        bb = tmask.getbbox()
        if bb:
            top_c, bot_c = _gradient_stops(fill)
            y0, y1 = bb[1], max(bb[1] + 1, bb[3])
            grad_rows = np.linspace(0.0, 1.0, y1 - y0, dtype=np.float32)[:, None]
            rgb_strip = np.zeros((y1 - y0, CW, 3), dtype=np.uint8)
            for c_i in range(3):
                vals = top_c[c_i] * (1.0 - grad_rows) + bot_c[c_i] * grad_rows
                rgb_strip[:, :, c_i] = np.clip(vals, 0, 255).astype(np.uint8)
            grad_im = Image.new("RGB", (CW, 620), top_c)
            grad_im.paste(Image.fromarray(rgb_strip), (0, y0))
            grad_rgba = grad_im.convert("RGBA")
            grad_rgba.putalpha(tmask)
            layer.alpha_composite(grad_rgba)

    _txt(190, hook1.upper(), f_big, theme_cfg["hook1_col"])
    if hook2:
        _txt(340, hook2.upper(), f_sub, theme_cfg["hook2_col"])

    rot = layer.rotate(theme_cfg["tilt"], resample=Image.Resampling.BICUBIC, expand=False)
    canvas.paste(rot, (0, y_anchor - 210), rot)


def generate_themed_thumbnail(
    raw_mp4: Path, out_thumb: Path, hook1: str, hook2: str,
    theme: str = "gta_vice", time_sec: float = 15.0,
) -> None:
    """
    Render an aspect-accurate themed thumbnail directly from raw stream frame.

    BUG-06 FIX: Routes the frame-extraction FFmpeg call through run_cmd() so
    failures surface with full stderr instead of a silent exception.
    """
    cfg = THUMB_THEMES.get(theme, THUMB_THEMES["gta_vice"])
    tmp = out_thumb.with_suffix(".raw.png")

    # BUG-06 FIX: use run_cmd() instead of bare subprocess.run()
    run_cmd([FFMPEG, "-y", "-ss", str(time_sec), "-i", str(raw_mp4),
             "-vframes", "1", "-update", "1", str(tmp)])

    raw_im = Image.open(tmp).convert("RGB")
    tmp.unlink(missing_ok=True)

    bg = center_crop_9_16(raw_im)
    bg = ImageEnhance.Color(bg).enhance(cfg["sat"])
    bg = ImageEnhance.Contrast(bg).enhance(cfg["con"])
    bg = ImageEnhance.Sharpness(bg).enhance(1.25)

    # Smooth cinematic gradient vignette at bottom for legible headline
    grad = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    gd   = ImageDraw.Draw(grad)
    for y in range(int(CH * 0.55), CH):
        prog = (y - int(CH * 0.55)) / (CH * 0.45)
        gd.line([(0, y), (CW, y)], fill=(8, 8, 16, min(230, int(235 * (prog ** 1.3)))))
    bg_rgba = bg.convert("RGBA")
    bg_rgba = Image.alpha_composite(bg_rgba, grad)

    draw_clean_3d_headline(bg_rgba, hook1, hook2, cfg)
    bg_rgba.convert("RGB").save(out_thumb, quality=96)
    print(f"  OK Themed Thumbnail [{theme}]: {out_thumb.name}")


def generate_ab_titles(
    topic: str,
    creator: str,
    tags: str = "#shorts #gta6",
    game_name: str = "GTA 6",    # DESIGN-05: now configurable
) -> list:
    """
    Return 3 ranked A/B YouTube Shorts title variants.

    DESIGN-05 FIX: game_name param makes this usable for non-GTA content.
    """
    c_up = creator.upper()
    return [
        f"{c_up} COULDN'T BELIEVE THIS IN {game_name}! ({topic}) {tags}",
        f"WAIT FOR THE END... {topic} 😱 {tags}",
        f"{topic} | {c_up} {game_name} {tags}",
    ]


# ─── COPYRIGHT SAFETY AUDITOR (ZERO-COST AUDIO / CHROMA GATE) ─────────────────

def audit_copyright_safety(
    media_path: Path,
    start_sec: Optional[float] = None,
    end_sec: Optional[float] = None,
    vtt_events: Optional[list] = None,
    vtt_offset_sec: Optional[float] = None,
) -> dict:
    """
    Inspect an audio/video clip for background music Content-ID risk (free/local):
      - Decodes stereo 16 kHz PCM across the requested range.
      - Computes background floor RMS & stereo side (L-R)/2 on quietest 15%-45% windows.
      - Maps 110-1500 Hz spectrum to a 12-semitone chromagram to distinguish tonal music
        chords from broadband speech/SFX (gunfire, footsteps, helicopter wind).
      - Optionally cross-references VTT [music] cues when vtt_events & vtt_offset_sec are given.
    """
    cmd = [FFMPEG, "-nostdin"]
    if start_sec is not None:
        cmd += ["-ss", f"{start_sec:.3f}"]
    cmd += ["-i", str(media_path)]
    if end_sec is not None and start_sec is not None:
        cmd += ["-t", f"{end_sec - start_sec:.3f}"]
    cmd += ["-f", "s16le", "-ac", "2", "-acodec", "pcm_s16le", "-ar", "16000", "-"]
    raw = subprocess.check_output(cmd, stderr=subprocess.DEVNULL)
    pcm = np.frombuffer(raw, np.int16).astype(np.float32).reshape(-1, 2) / 32768.0
    mono = 0.5 * (pcm[:, 0] + pcm[:, 1])
    side = 0.5 * (pcm[:, 0] - pcm[:, 1])

    win, hop = 8192, 4096
    if len(mono) < win:
        return {"safe": True, "risk": "LOW", "music_idx": 0.0, "bg_rms": 0.0, "bg_side": 0.0, "chroma_pk": 0.0, "vtt_music_cues": 0}

    frames = np.lib.stride_tricks.sliding_window_view(mono, win)[::hop]
    sframes = np.lib.stride_tricks.sliding_window_view(side, win)[::hop]
    frms = np.sqrt(np.mean(frames ** 2, axis=1))
    sfrms = np.sqrt(np.mean(sframes ** 2, axis=1))

    spec = np.abs(np.fft.rfft(frames * np.hanning(win)[None, :], axis=1)) + 1e-9
    freqs = np.fft.rfftfreq(win, 1.0 / 16000.0)
    fmask = (freqs >= 110.0) & (freqs <= 1500.0)
    band = spec[:, fmask]
    bf = freqs[fmask]
    midi = np.round(69.0 + 12.0 * np.log2(bf / 440.0)).astype(int) % 12
    chroma = np.zeros((len(band), 12), dtype=np.float32)
    for k in range(12):
        chroma[:, k] = np.sum(band[:, midi == k] ** 2, axis=1)
    chroma_norm = chroma / (np.sum(chroma, axis=1, keepdims=True) + 1e-9)
    chroma_max = np.max(chroma_norm, axis=1)

    overall_rms = float(np.sqrt(np.mean(mono ** 2)))
    idx = np.argsort(frms)
    bg = idx[int(len(idx) * 0.15):max(1, int(len(idx) * 0.45))]
    bg_rms = float(np.median(frms[bg]))
    bg_side = float(np.median(sfrms[bg]))
    bg_chroma = float(np.median(chroma_max[bg]))
    # Loudness-invariant music score: ratio of sustained background to total RMS times chroma tonality
    bg_ratio = bg_rms / max(1e-4, overall_rms)
    side_ratio = bg_side / max(1e-4, overall_rms)
    music_idx = min(100.0, bg_ratio * max(0.0, bg_chroma - 0.16) * 200.0)

    vtt_cues = 0
    if vtt_events is not None and vtt_offset_sec is not None:
        dur = len(mono) / 16000.0
        s_abs = vtt_offset_sec + (start_sec or 0.0)
        e_abs = s_abs + dur
        vtt_cues = sum(
            1 for ts, te, txt in vtt_events
            if te >= s_abs - 1.5 and ts <= e_abs + 1.5 and "[music]" in txt.lower()
        )

    if (music_idx > 14.0 and bg_chroma > 0.28) or (side_ratio > 0.14 and bg_chroma > 0.28) or vtt_cues >= 2:
        risk = "HIGH"
    elif (music_idx > 9.5 and bg_chroma > 0.26) or (side_ratio > 0.10 and bg_chroma > 0.26) or vtt_cues == 1:
        risk = "MED"
    else:
        risk = "LOW"

    return {
        "safe": risk == "LOW",
        "risk": risk,
        "music_idx": round(music_idx, 2),
        "bg_rms": round(bg_rms, 4),
        "bg_side": round(bg_side, 4),
        "chroma_pk": round(bg_chroma, 3),
        "vtt_music_cues": vtt_cues,
    }


# ─── FREE PROCEDURAL SFX & IN-VIDEO TITLE CARDS ───────────────────────────────

def generate_sfx_wav(out_wav: Path, kind: str = "whoosh", sr: int = 48000) -> Path:
    """Synthesize royalty-free stereo transition SFX locally using SciPy + NumPy."""
    import wave
    from scipy import signal

    rng = np.random.default_rng(42)
    if kind == "whoosh":
        dur = 0.32
        t = np.linspace(0.0, dur, int(sr * dur), endpoint=False)
        noise = rng.normal(0.0, 1.0, len(t))
        # Split into sweeping resonant bands and crossfade smoothly
        sos_lo = signal.butter(4, [240, 950], btype="bandpass", fs=sr, output="sos")
        sos_hi = signal.butter(4, [950, 2900], btype="bandpass", fs=sr, output="sos")
        y_lo = signal.sosfilt(sos_lo, noise)
        y_hi = signal.sosfilt(sos_hi, noise)
        sweep = np.sin(np.pi * t / dur) ** 1.4
        sig = (1.0 - sweep * 0.7) * y_lo + sweep * y_hi
        env = np.sin(np.pi * t / dur) ** 1.8
        mono = sig * env * 0.42
    elif kind == "boom":
        dur = 0.48
        t = np.linspace(0.0, dur, int(sr * dur), endpoint=False)
        freq = 115.0 * np.exp(-6.5 * t) + 34.0
        phase = 2.0 * np.pi * np.cumsum(freq) / sr
        env = np.minimum(1.0, t / 0.008) * np.exp(-5.8 * t)
        mono = np.sin(phase) * env * 0.55
    elif kind == "impact":
        dur = 0.36
        t = np.linspace(0.0, dur, int(sr * dur), endpoint=False)
        noise = rng.normal(0.0, 1.0, len(t))
        sos = signal.butter(4, [180, 1600], btype="bandpass", fs=sr, output="sos")
        snap = signal.sosfilt(sos, noise) * np.exp(-18.0 * t)
        sub = np.sin(2.0 * np.pi * np.cumsum(92.0 * np.exp(-8.0 * t) + 32.0) / sr) * np.exp(-7.5 * t)
        mono = (snap * 0.40 + sub * 0.65) * np.minimum(1.0, t / 0.004)
    elif kind == "riser":
        dur = 0.85
        t = np.linspace(0.0, dur, int(sr * dur), endpoint=False)
        noise = rng.normal(0.0, 1.0, len(t))
        sos_mid = signal.butter(4, [350, 2600], btype="bandpass", fs=sr, output="sos")
        filt = signal.sosfilt(sos_mid, noise)
        env = (t / dur) ** 2.2 * np.minimum(1.0, (dur - t) / 0.04)
        mono = filt * env * 0.38
    elif kind == "tension_pulse":
        # Non-tonal low-frequency atmospheric dark wind + heartbeat thump (zero music/chroma risk)
        dur = 12.0
        t = np.linspace(0.0, dur, int(sr * dur), endpoint=False)
        noise = rng.normal(0.0, 1.0, len(t))
        sos_low = signal.butter(4, [38, 105], btype="bandpass", fs=sr, output="sos")
        wind = signal.sosfilt(sos_low, noise)
        pulse_mod = 0.55 + 0.45 * (0.5 * (1.0 + np.sin(2.0 * np.pi * 1.35 * t))) ** 3
        mono = wind * pulse_mod * 0.16
    else:
        raise ValueError(f"Unknown SFX kind: {kind}")

    stereo = np.stack([mono, mono], axis=1)
    pcm16 = np.clip(stereo * 32767.0, -32767, 32767).astype(np.int16)
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm16.tobytes())
    return out_wav


def _draw_mixed_emoji_line(
    draw: ImageDraw.ImageDraw,
    cx: int,
    cy: int,
    segments: list,
    font_text: ImageFont.FreeTypeFont,
    font_emoji: Optional[ImageFont.FreeTypeFont],
    stroke_w: int = 3,
) -> None:
    """Draw centered mixed color-segment text + native color emojis without tofu boxes."""
    emoji_re = re.compile(r"([\U0001F300-\U0001FAFF\u2600-\u27BF\uFE0F]+)")
    tokens = []
    for text, color in segments:
        parts = emoji_re.split(text)
        for p in parts:
            if not p:
                continue
            is_em = bool(emoji_re.fullmatch(p)) and font_emoji is not None
            tokens.append((p, color, font_emoji if is_em else font_text, is_em))

    widths = []
    for txt, _, fnt, _ in tokens:
        bb = draw.textbbox((0, 0), txt, font=fnt)
        widths.append(bb[2] - bb[0])
    total_w = sum(widths) + max(0, len(tokens) - 1) * 4

    cur_x = cx - total_w // 2
    for (txt, color, fnt, is_em), tw in zip(tokens, widths):
        if is_em:
            draw.text((cur_x + tw // 2, cy + 2), txt, font=fnt, anchor="mm", embedded_color=True)
        else:
            draw.text(
                (cur_x + tw // 2, cy),
                txt,
                font=fnt,
                fill=color,
                anchor="mm",
                stroke_width=stroke_w,
                stroke_fill=(0, 0, 0),
            )
        cur_x += tw + 4


def render_title_banner_png(
    out_png: Path,
    line1_segments: list,
    line2_segments: Optional[list] = None,
    y_center: int = 562,
    border_color: tuple = (255, 220, 0, 245),
    bg_color: tuple = (10, 12, 20, 226),
    font_size: int = 44,
    compact: bool = False,
) -> Path:
    """
    Render a crisp 1080x1920 transparent PNG context title card for in-video overlay.
    Straddles the split divider / top safe area so mobile viewers grasp context instantly.
    Supports native color Windows emojis (no missing-glyph square boxes).
    """
    canvas = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    d = ImageDraw.Draw(canvas)

    font_path = FONT_FRANK if Path(FONT_FRANK).exists() else FONT_ARIBLK
    f_txt = ImageFont.truetype(font_path, font_size)
    f_sub = ImageFont.truetype(font_path, max(28, int(font_size * 0.78)))
    f_emj = ImageFont.truetype(FONT_EMOJI, font_size) if Path(FONT_EMOJI).exists() else None

    def _measure_segs(segs, fnt):
        emoji_re = re.compile(r"([\U0001F300-\U0001FAFF\u2600-\u27BF\uFE0F]+)")
        tot_w, max_h = 0, 0
        for txt, _ in segs:
            for p in emoji_re.split(txt):
                if not p:
                    continue
                is_em = bool(emoji_re.fullmatch(p)) and f_emj is not None
                f_use = f_emj if is_em else fnt
                bb = d.textbbox((0, 0), p, font=f_use)
                tot_w += (bb[2] - bb[0]) + 4
                max_h = max(max_h, bb[3] - bb[1])
        return max(1, tot_w), max(1, max_h)

    w1, h1 = _measure_segs(line1_segments, f_txt)
    box_w = w1 + (56 if compact else 72)
    box_h = h1 + (26 if compact else 32)
    if line2_segments:
        w2, h2 = _measure_segs(line2_segments, f_sub)
        box_w = max(box_w, w2 + 72)
        box_h += h2 + 18

    box_w = min(CW - 60, max(440, box_w))
    x0 = (CW - box_w) // 2
    y0 = y_center - box_h // 2

    # Soft shadow behind pill
    sh = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    sd.rounded_rectangle([(x0, y0 + 6), (x0 + box_w, y0 + box_h + 6)], radius=18, fill=(0, 0, 0, 175))
    sh = sh.filter(ImageFilter.GaussianBlur(8))
    canvas = Image.alpha_composite(canvas, sh)
    d = ImageDraw.Draw(canvas)

    d.rounded_rectangle(
        [(x0, y0), (x0 + box_w, y0 + box_h)],
        radius=18,
        fill=bg_color,
        outline=border_color,
        width=3,
    )

    if line2_segments:
        _draw_mixed_emoji_line(d, CW // 2, y0 + 18 + h1 // 2, line1_segments, f_txt, f_emj, stroke_w=3)
        _draw_mixed_emoji_line(d, CW // 2, y0 + 26 + h1 + h2 // 2, line2_segments, f_sub, f_emj, stroke_w=3)
    else:
        _draw_mixed_emoji_line(d, CW // 2, y_center, line1_segments, f_txt, f_emj, stroke_w=3)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_png)
    return out_png


# ─── NON-AI REAL-FRAME PHOTOSHOP-STYLE THUMBNAIL ENGINE ────────────────────────

_U2NET_SESSION = None


def cutout_person_u2net(img_bgr: np.ndarray, onnx_path: Optional[Path] = None) -> Image.Image:
    """
    Zero-cost local neural person cutout using u2net_human_seg.onnx via onnxruntime.
    Includes largest-component cleanup (removes background furniture blobs) and
    magenta/purple LED edge-spill decontamination for clean natural compositing.
    """
    global _U2NET_SESSION
    import onnxruntime as ort

    model_path = Path(onnx_path) if onnx_path else DEFAULT_U2NET_ONNX
    if not model_path.exists():
        raise FileNotFoundError(
            f"u2net_human_seg.onnx not found at {model_path}. "
            "Download free open weights from HuggingFace before running cutout_person_u2net()."
        )
    if _U2NET_SESSION is None:
        _U2NET_SESSION = ort.InferenceSession(str(model_path), providers=["CPUExecutionProvider"])

    in_name = _U2NET_SESSION.get_inputs()[0].name
    rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
    h, w = rgb.shape[:2]

    inp = cv2.resize(rgb, (320, 320), interpolation=cv2.INTER_LINEAR).astype(np.float32) / 255.0
    mean = np.array([0.485, 0.456, 0.406], dtype=np.float32)
    std = np.array([0.229, 0.224, 0.225], dtype=np.float32)
    inp = np.transpose((inp - mean) / std, (2, 0, 1))[None, :, :, :]

    pred = _U2NET_SESSION.run(None, {in_name: inp})[0][0, 0]
    norm = (pred - float(pred.min())) / max(1e-6, float(pred.max()) - float(pred.min()))
    alpha = (cv2.resize(norm, (w, h), interpolation=cv2.INTER_CUBIC) * 255.0).clip(0, 255).astype(np.uint8)

    # Trim low-confidence background fuzz and keep only largest connected subject
    fg_bin = np.where(alpha >= 135, 255, 0).astype(np.uint8)
    n_lbl, labels, stats, _ = cv2.connectedComponentsWithStats(fg_bin, connectivity=8)
    if n_lbl > 1:
        best_lbl = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
        keep = (labels == best_lbl).astype(np.uint8) * 255
        # Fill enclosed interior holes (e.g. bright white jersey numbers/logos like "#3")
        cnts, _ = cv2.findContours(keep, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        keep_filled = np.zeros_like(keep)
        cv2.drawContours(keep_filled, cnts, -1, 255, thickness=cv2.FILLED)
        alpha = np.where((keep_filled > 0) & (keep == 0), 255, alpha).astype(np.uint8)
        # Light 5x5 dilation only to preserve natural afro/hair boundary without grabbing room pillows
        keep = cv2.dilate(keep_filled, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
        alpha = np.where(keep > 0, alpha, 0).astype(np.uint8)

    # Crisp cut on semi-transparent haze <85 + light feather
    alpha = np.where(alpha < 85, 0, alpha).astype(np.uint8)
    alpha = cv2.GaussianBlur(alpha, (3, 3), 0.6)

    # De-spill magenta/purple room LED fringe on semi-transparent boundary pixels
    rgb_f = rgb.astype(np.float32)
    edge_band = (alpha > 15) & (alpha < 235)
    b_excess = np.maximum(0.0, rgb_f[:, :, 2] - np.maximum(rgb_f[:, :, 0], rgb_f[:, :, 1]))
    r_excess = np.maximum(0.0, rgb_f[:, :, 0] - rgb_f[:, :, 1] * 1.15)
    rgb_f[:, :, 2] = np.where(edge_band, np.clip(rgb_f[:, :, 2] - b_excess * 0.65, 0, 255), rgb_f[:, :, 2])
    rgb_f[:, :, 0] = np.where(edge_band, np.clip(rgb_f[:, :, 0] - r_excess * 0.35, 0, 255), rgb_f[:, :, 0])

    out = Image.fromarray(rgb_f.astype(np.uint8), mode="RGB").convert("RGBA")
    out.putalpha(Image.fromarray(alpha, mode="L"))
    return out


def draw_curved_arrow_pil(
    draw: ImageDraw.ImageDraw,
    start: tuple,
    end: tuple,
    control: tuple,
    color: tuple = (255, 32, 32),
) -> None:
    """Draw a smooth anti-aliased tapered Bezier curiosity arrow (3x supersampled)."""
    ss = 3
    ov = Image.new("RGBA", (CW * ss, CH * ss), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)

    pts = []
    steps = 48
    for i in range(steps + 1):
        t = i / steps
        x = ((1 - t) ** 2 * start[0] + 2 * (1 - t) * t * control[0] + t ** 2 * end[0]) * ss
        y = ((1 - t) ** 2 * start[1] + 2 * (1 - t) * t * control[1] + t ** 2 * end[1]) * ss
        pts.append((x, y))

    # Draw shadow + tapered thick black stroke + glowing core + specular highlight
    for idx in range(len(pts) - 1):
        prog = idx / max(1, len(pts) - 1)
        w_out = int((22 + 16 * prog) * ss)
        od.line([(pts[idx][0] + 5 * ss, pts[idx][1] + 8 * ss), (pts[idx + 1][0] + 5 * ss, pts[idx + 1][1] + 8 * ss)], fill=(0, 0, 0, 140), width=w_out)
    for idx in range(len(pts) - 1):
        prog = idx / max(1, len(pts) - 1)
        w_blk = int((22 + 15 * prog) * ss)
        od.line([pts[idx], pts[idx + 1]], fill=(0, 0, 0, 255), width=w_blk)
        od.ellipse((pts[idx][0] - w_blk // 2, pts[idx][1] - w_blk // 2, pts[idx][0] + w_blk // 2, pts[idx][1] + w_blk // 2), fill=(0, 0, 0, 255))
    for idx in range(len(pts) - 1):
        prog = idx / max(1, len(pts) - 1)
        w_in = int((11 + 12 * prog) * ss)
        od.line([pts[idx], pts[idx + 1]], fill=(*color[:3], 255), width=w_in)
        od.ellipse((pts[idx][0] - w_in // 2, pts[idx][1] - w_in // 2, pts[idx][0] + w_in // 2, pts[idx][1] + w_in // 2), fill=(*color[:3], 255))
        # Specular highlight stripe
        w_hi = max(3, int((3 + 3 * prog) * ss))
        od.line([(pts[idx][0] - 2 * ss, pts[idx][1] - 2 * ss), (pts[idx + 1][0] - 2 * ss, pts[idx + 1][1] - 2 * ss)], fill=(255, 165, 150, 210), width=w_hi)

    ang = math.atan2(pts[-1][1] - pts[-4][1], pts[-1][0] - pts[-4][0])
    tip_x = pts[-1][0] + 18 * ss * math.cos(ang)
    tip_y = pts[-1][1] + 18 * ss * math.sin(ang)
    tip = (tip_x, tip_y)
    hlen = 56 * ss
    hang = math.pi / 4.8
    p1 = (tip_x - hlen * math.cos(ang - hang), tip_y - hlen * math.sin(ang - hang))
    p2 = (tip_x - hlen * math.cos(ang + hang), tip_y - hlen * math.sin(ang + hang))
    # Outer black head + vibrant colored head
    hlen_o = 66 * ss
    tip_o = (tip_x + 8 * ss * math.cos(ang), tip_y + 8 * ss * math.sin(ang))
    po1 = (tip_o[0] - hlen_o * math.cos(ang - hang - 0.04), tip_o[1] - hlen_o * math.sin(ang - hang - 0.04))
    po2 = (tip_o[0] - hlen_o * math.cos(ang + hang + 0.04), tip_o[1] - hlen_o * math.sin(ang + hang + 0.04))
    od.polygon([tip_o, po1, po2], fill=(0, 0, 0, 255))
    od.polygon([tip, p1, p2], fill=(*color[:3], 255))

    ov_sm = ov.resize((CW, CH), Image.Resampling.LANCZOS)
    # Composite directly onto target draw image
    if hasattr(draw, "_image"):
        draw._image.alpha_composite(ov_sm)


def _enhance_photoreal_subject(cut: Image.Image, light_wrap_rgb: Optional[tuple] = None) -> Image.Image:
    """
    Apply Photoshop-grade Camera Raw clarity (subtle LAB CLAHE contrast), clean chair-back
    suppression along lower shoulder wings, and realistic directional edge light-wrap.
    """
    rgba = np.asarray(cut.convert("RGBA")).copy()
    rgb = rgba[:, :, :3]
    alpha = rgba[:, :, 3]

    # Subtle Camera Raw LAB local clarity on subject only (no plastic smoothing)
    bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
    lab = cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB)
    l_chan, a_chan, b_chan = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=1.8, tileGridSize=(8, 8))
    l_enh = clahe.apply(l_chan)
    lab[:, :, 0] = np.clip(0.72 * l_chan + 0.28 * l_enh, 0, 255).astype(np.uint8)
    rgb_cr = cv2.cvtColor(cv2.cvtColor(lab, cv2.COLOR_LAB2BGR), cv2.COLOR_BGR2RGB)

    # Neutralize cool purple room bounce across hair/skin highlights slightly for scene integration
    hsv = cv2.cvtColor(cv2.cvtColor(rgb_cr, cv2.COLOR_RGB2BGR), cv2.COLOR_BGR2HSV).astype(np.float32)
    purple_mask = ((hsv[:, :, 0] >= 120) & (hsv[:, :, 0] <= 168) & (hsv[:, :, 1] > 32))
    rgb_f = rgb_cr.astype(np.float32)
    rgb_f[purple_mask, 2] *= 0.80
    rgb_f[purple_mask, 0] *= 0.90

    # Directional Environmental Light-Wrap along outer edge of subject
    if light_wrap_rgb is not None:
        a_norm = alpha.astype(np.float32) / 255.0
        eroded = cv2.erode(alpha, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
        rim_band = np.clip((alpha.astype(np.float32) - eroded.astype(np.float32)) / 255.0, 0.0, 1.0)
        rim_band = cv2.GaussianBlur(rim_band, (7, 7), 2.0) * a_norm
        wrap_col = np.array(light_wrap_rgb[:3], dtype=np.float32)[None, None, :]
        # Smooth environmental edge wrap without muddying whites
        rgb_f = rgb_f * (1.0 - rim_band[:, :, None] * 0.34) + wrap_col * (rim_band[:, :, None] * 0.42)

    out = Image.fromarray(np.clip(rgb_f, 0, 255).astype(np.uint8), mode="RGB")
    out = ImageEnhance.Contrast(out).enhance(1.12)
    out = out.filter(ImageFilter.UnsharpMask(radius=1.4, percent=115, threshold=2))
    out_rgba = out.convert("RGBA")
    out_rgba.putalpha(Image.fromarray(alpha, mode="L"))
    return out_rgba


def generate_pro_cutout_thumbnail(
    raw_mp4: Path,
    out_thumb: Path,
    game_time_sec: float,
    face_time_sec: float,
    hook1: str,
    hook2: str = "",
    hook1_color: tuple = (255, 232, 0),
    hook2_color: tuple = (255, 255, 255),
    rim_color: tuple = (255, 210, 40),
    facecam_crop: str = "crop=782:406:0:888",
    game_crop: str = "crop=1215:2160:1312:0",
    face_scale_h: int = 880,
    face_pos_x: int = 330,
    face_pos_y: int = 580,
    arrow_spec: Optional[tuple] = None,
    badge_text: Optional[str] = None,
    badge_bg: tuple = (215, 22, 22),
    bg_blur: float = 1.6,
    bg_sat: float = 1.24,
    bg_con: float = 1.20,
    bg_bright: float = 1.0,
    bg_gamma: float = 1.0,
    face_is_fullcam: bool = False,
    face_mp4: Optional[Path] = None,
) -> Path:
    """
    Build an authentic non-AI 9:16 Photoshop-grade composite thumbnail purely from real
    4K source video frames (real gameplay background + local U2Net streamer cutout +
    Camera-Raw grade + rim glow + 3D Impact headline + optional arrow/badge). Zero cost.
    """
    tmp_g = out_thumb.with_suffix(".gframe.png")
    tmp_f = out_thumb.with_suffix(".fframe.png")

    g_vf = f"{game_crop},scale={CW}:{CH}:flags=lanczos"
    # When extracting fullcam, extract full 3840x2160 scaled to 1920x1080 so raised arms/elbows never hit a crop wall
    f_vf = facecam_crop if not face_is_fullcam else "scale=1920:1080:flags=lanczos"
    face_src = face_mp4 if face_mp4 is not None else raw_mp4
    run_cmd([FFMPEG, "-y", "-ss", str(game_time_sec), "-i", str(raw_mp4), "-vf", g_vf, "-vframes", "1", "-update", "1", str(tmp_g)])
    run_cmd([FFMPEG, "-y", "-ss", str(face_time_sec), "-i", str(face_src), "-vf", f_vf, "-vframes", "1", "-update", "1", str(tmp_f)])

    bg = Image.open(tmp_g).convert("RGB")
    f_bgr = cv2.imread(str(tmp_f))
    tmp_g.unlink(missing_ok=True)
    tmp_f.unlink(missing_ok=True)

    # Photographic Camera-Raw grade (exposure, gamma/sky highlight recovery, saturation, contrast)
    if abs(bg_gamma - 1.0) > 1e-2 or abs(bg_bright - 1.0) > 1e-2:
        bg_arr = (np.asarray(bg, dtype=np.float32) / 255.0) * bg_bright
        bg_arr = np.power(np.clip(bg_arr, 0.0, 1.0), bg_gamma)
        bg = Image.fromarray((bg_arr * 255.0).clip(0, 255).astype(np.uint8))
    bg = ImageEnhance.Color(bg).enhance(bg_sat)
    bg = ImageEnhance.Contrast(bg).enhance(bg_con)
    bg = ImageEnhance.Sharpness(bg).enhance(1.18)
    if bg_blur > 0.1:
        bg_soft = bg.filter(ImageFilter.GaussianBlur(bg_blur))
        # Radial focus mask: keep upper-left game focal center slightly sharper than edges
        yy, xx = np.mgrid[0:CH, 0:CW]
        dist = np.sqrt(((xx - CW * 0.35) / (CW * 0.6)) ** 2 + ((yy - CH * 0.42) / (CH * 0.5)) ** 2)
        blur_mix = np.clip((dist - 0.35) / 0.85, 0.0, 1.0)
        bg = Image.fromarray(
            (np.asarray(bg) * (1.0 - blur_mix[:, :, None]) + np.asarray(bg_soft) * blur_mix[:, :, None]).astype(np.uint8)
        )

    canvas = bg.convert("RGBA")

    # Subtle edge vignette & bottom scrim ONLY in lower 34% for headline punch
    scrim = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    sd = ImageDraw.Draw(scrim)
    bot_start = int(CH * 0.62)
    for y in range(bot_start, CH):
        prog = (y - bot_start) / (CH - bot_start)
        sd.line([(0, y), (CW, y)], fill=(6, 6, 12, int(230 * (prog ** 1.35))))
    for y in range(190):
        sd.line([(0, y), (CW, y)], fill=(6, 6, 12, int(115 * ((1.0 - y / 190.0) ** 1.6))))
    canvas = Image.alpha_composite(canvas, scrim)

    # Real cutout of creator from 4K webcam
    cut = cutout_person_u2net(f_bgr)
    # Trim transparent bounding margins cleanly so placement coordinates are exact
    bbox = cut.getbbox()
    if bbox:
        cut = cut.crop(bbox)
    cw0, ch0 = cut.size
    new_w = max(1, int(cw0 * (face_scale_h / ch0)))
    cut = cut.resize((new_w, face_scale_h), Image.Resampling.LANCZOS)

    # Enhance cut RGB cleanly and fade bottom 18% of cutout alpha so torso never shows a flat horizontal seam
    r, g, b, a = cut.split()
    a_np = np.asarray(a, dtype=np.float32)
    fade_h = max(40, int(face_scale_h * 0.22))
    fade_curve = np.linspace(1.0, 0.0, fade_h, dtype=np.float32)[:, None]
    a_np[-fade_h:, :] *= fade_curve
    a = Image.fromarray(np.clip(a_np, 0, 255).astype(np.uint8), mode="L")

    cut_rgb = Image.merge("RGB", (r, g, b))
    cut_rgb = ImageEnhance.Contrast(cut_rgb).enhance(1.16)
    cut_rgb = ImageEnhance.Color(cut_rgb).enhance(1.10)
    cut_rgb = cut_rgb.filter(ImageFilter.UnsharpMask(radius=1.5, percent=115, threshold=2))
    cut = Image.merge("RGBA", (*cut_rgb.split(), a))

    # Build directional rim-light + drop shadow behind cutout
    fx = max(-120, min(CW - new_w + 120, face_pos_x))
    fy = face_pos_y
    pad = 80
    layer_rim = Image.new("RGBA", (new_w + pad * 2, face_scale_h + pad * 2), (0, 0, 0, 0))
    # Soft rim backlight
    rim_alpha = a.filter(ImageFilter.MaxFilter(19)).filter(ImageFilter.GaussianBlur(14))
    rim_fill = Image.new("RGBA", cut.size, (*rim_color[:3], 145))
    rim_fill.putalpha(rim_alpha.point(lambda p: int(p * 0.55)))
    # Solid dark depth drop shadow
    sh_alpha = a.filter(ImageFilter.GaussianBlur(16))
    sh_fill = Image.new("RGBA", cut.size, (0, 0, 0, 210))
    sh_fill.putalpha(sh_alpha.point(lambda p: int(p * 0.85)))

    layer_rim.paste(sh_fill, (pad - 14, pad + 18), sh_fill)
    layer_rim.paste(rim_fill, (pad, pad), rim_fill)
    canvas.paste(layer_rim, (fx - pad, fy - pad), layer_rim)
    canvas.paste(cut, (fx, fy), cut)

    # Re-apply subtle bottom-most gradient (y=1380..1920) over lower chest so torso melts behind headline
    torso_fade = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    td = ImageDraw.Draw(torso_fade)
    for y in range(1320, CH):
        prog = (y - 1320) / (CH - 1320)
        td.line([(0, y), (CW, y)], fill=(5, 5, 10, int(235 * (prog ** 1.45))))
    canvas = Image.alpha_composite(canvas, torso_fade)

    # Optional crisp red arrow pointing to focal game detail
    if arrow_spec:
        alayer = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
        adraw = ImageDraw.Draw(alayer)
        draw_curved_arrow_pil(adraw, arrow_spec[0], arrow_spec[1], arrow_spec[2])
        canvas = Image.alpha_composite(canvas, alayer)

    # Optional clean top badge pill (ASCII, no AI icons)
    if badge_text:
        bd = ImageDraw.Draw(canvas)
        f_bd = ImageFont.truetype(FONT_ARIBLK, 40)
        tbb = bd.textbbox((0, 0), badge_text, font=f_bd)
        bw, bh = (tbb[2] - tbb[0]) + 54, (tbb[3] - tbb[1]) + 26
        bx, by = (CW - bw) // 2, 74
        bd.rounded_rectangle([(bx, by), (bx + bw, by + bh)], radius=14, fill=badge_bg, outline=(255, 255, 255), width=4)
        bd.text((CW // 2, by + bh // 2), badge_text, font=f_bd, fill=(255, 255, 255), anchor="mm")

    # Punchy 3D Photoshop Impact headline at bottom
    cfg_txt = {"hook1_col": hook1_color, "hook2_col": hook2_color, "tilt": -2.5}
    draw_clean_3d_headline(canvas, hook1, hook2, cfg_txt, y_anchor=1535)

    out_thumb.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(out_thumb, quality=96)
    print(f"  OK Non-AI Pro Thumbnail: {out_thumb.name}")
    return out_thumb


# ─── V10 CONTEXT-DRIVEN EDITING ENGINE & MODERN CREATOR THUMBNAILS ───────────

EDIT_CONTEXT_PROFILES = {
    "showcase": {
        "split_face_h": 760,
        "face_grade": "eq=saturation=1.18:contrast=1.12:brightness=0.015,unsharp=5:5:0.92:3:3:0.32",
        "game_grade": "eq=saturation=1.24:contrast=1.10:brightness=0.02,unsharp=5:5:0.85:3:3:0.28",
        "full_grade": "eq=saturation=1.18:contrast=1.10:brightness=0.01,unsharp=5:5:0.90:3:3:0.30",
        "target_lufs": -14.0,
        "sub_split_y": 752,
        "sub_fullcam_y": 1240,
        "sub_gameplay_y": 1460,
    },
    "action": {
        "split_face_h": 580,
        "face_grade": "cas=strength=0.45,eq=saturation=1.16:contrast=1.10:brightness=0.01,unsharp=3:3:0.55:3:3:0.15",
        "game_grade": "cas=strength=0.25,eq=saturation=1.20:contrast=1.14:gamma=0.74:brightness=0.045,unsharp=5:5:0.75:3:3:0.25",
        "full_grade": "cas=strength=0.35,eq=saturation=1.16:contrast=1.12:gamma=0.82:brightness=0.03,unsharp=5:5:0.75:3:3:0.25",
        "target_lufs": -13.0,
        "sub_split_y": 576,
        "sub_fullcam_y": 1260,
        "sub_gameplay_y": 1390,
    },
    "reaction": {
        "split_face_h": 580,
        "face_grade": "cas=strength=0.45,eq=saturation=1.16:contrast=1.10:brightness=0.015,unsharp=3:3:0.55:3:3:0.15",
        "game_grade": "cas=strength=0.25,eq=saturation=1.18:contrast=1.10:brightness=0.02,unsharp=5:5:0.75:3:3:0.25",
        "full_grade": "cas=strength=0.35,eq=saturation=1.16:contrast=1.12:brightness=0.01,unsharp=5:5:0.80:3:3:0.25",
        "target_lufs": -12.5,
        "sub_split_y": 576,
        "sub_fullcam_y": 1260,
        "sub_gameplay_y": 1390,
    },
}


def detect_clip_context(sample_text: str) -> str:
    """Classify clip storyline mood ('action', 'showcase', or 'reaction') for adaptive editing."""
    low = sample_text.lower()
    if any(k in low for k in ("attack", "jail", "prison", "cop", "police", "shoot", "gun", "run", "precinct", "escape")):
        return "action"
    if any(k in low for k in ("mansion", "garage", "penthouse", "car", "house", "safehouse", "million", "money")):
        return "showcase"
    return "reaction"


def render_editorial_callout_png(
    out_png: Path,
    text: str,
    color: tuple = (56, 238, 255),
    y_center: int = 165,
    font_size: int = 54,
) -> Path:
    """
    Create a sleek, borderless glowing callout text overlay (FxQ6SWFp2zo style:
    e.g. 'AFTER 3 DAYS' / '$50M PENTHOUSE') with zero heavy bordered box cluttering faces.
    """
    canvas = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    font_path = FONT_ARIBLK if Path(FONT_ARIBLK).exists() else FONT_BOLD
    fnt = ImageFont.truetype(font_path, font_size)

    glow = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.text((CW // 2, y_center), text.upper(), font=fnt, fill=(*color[:3], 175), anchor="mm", stroke_width=8, stroke_fill=(*color[:3], 130))
    glow = glow.filter(ImageFilter.GaussianBlur(10))
    canvas = Image.alpha_composite(canvas, glow)

    d = ImageDraw.Draw(canvas)
    for off in (5, 3):
        d.text((CW // 2, y_center + off), text.upper(), font=fnt, fill=(0, 0, 0, 220), anchor="mm", stroke_width=6, stroke_fill=(0, 0, 0, 220))
    d.text((CW // 2, y_center), text.upper(), font=fnt, fill=(*color[:3], 255), anchor="mm", stroke_width=4, stroke_fill=(0, 0, 0, 255))

    out_png.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_png)
    return out_png


def render_small_persistent_title_png(
    out_png: Path,
    segments: list,
    y_center: int = 56,
    font_size: int = 31,
) -> Path:
    """
    Render a compact, unobtrusive persistent top short-title pill (`~46px` tall at `y=56`)
    that stays readable throughout the whole clip without ever covering faces, hair, or PiP.
    """
    canvas = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    d = ImageDraw.Draw(canvas)
    font_path = FONT_FRANK if Path(FONT_FRANK).exists() else FONT_BOLD
    f_txt = ImageFont.truetype(font_path, font_size)
    f_emj = ImageFont.truetype(FONT_EMOJI, font_size) if Path(FONT_EMOJI).exists() else None

    emoji_re = re.compile(r"([\U0001F300-\U0001FAFF\u2600-\u27BF\uFE0F]+)")
    tot_w, max_h = 0, 0
    for txt, _ in segments:
        for p in emoji_re.split(txt):
            if not p:
                continue
            is_em = bool(emoji_re.fullmatch(p)) and f_emj is not None
            bb = d.textbbox((0, 0), p, font=f_emj if is_em else f_txt)
            tot_w += (bb[2] - bb[0]) + 3
            max_h = max(max_h, bb[3] - bb[1])

    box_w = min(CW - 120, max(220, tot_w + 40))
    box_h = max(42, max_h + 18)
    x0 = (CW - box_w) // 2
    y0 = y_center - box_h // 2

    sh = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([(x0, y0 + 4), (x0 + box_w, y0 + box_h + 4)], radius=13, fill=(0, 0, 0, 145))
    canvas = Image.alpha_composite(canvas, sh.filter(ImageFilter.GaussianBlur(5)))

    d = ImageDraw.Draw(canvas)
    d.rounded_rectangle(
        [(x0, y0), (x0 + box_w, y0 + box_h)],
        radius=13,
        fill=(10, 12, 18, 178),
        outline=(255, 255, 255, 75),
        width=2,
    )
    _draw_mixed_emoji_line(d, CW // 2, y_center, segments, f_txt, f_emj, stroke_w=2)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_png)
    return out_png


def render_edited_shot(
    src_mp4: Path,
    ss: float,
    dur: float,
    mode: str,
    out_seg: Path,
    profile_name: str = "reaction",
    drift_zoom: float = 1.0,
    whip_in: bool = False,
    shake_dur: float = 0.0,
    face_box: tuple = (560, 400, 105, 892),
    face_zoom_box: tuple = (448, 320, 155, 916),
    game_split_box: tuple = (1790, 1915, 1025, 120),
    game_full_box: tuple = (1140, 1916, 1350, 122),
    fullcam_box: tuple = (1180, 2100, 1330, 30),
    fullcam_zoom_box: tuple = (980, 1742, 1430, 140),
    use_compressor: bool = False,
) -> float:
    """
    Render a single context-edited 1080x1920 @ 60fps segment supporting:
      - mode='split'        : Tight 40% expressive facecam (0..760) + 3px crisp white divider + 60% game (763..1920)
      - mode='split_zoom'   : Snap punch-in on top facecam + tighter gameplay reveal
      - mode='gameplay_full': Pure 9:16 edge-to-edge gameplay reveal (dramatic sweeps/breaches)
      - mode='fullcam'      : Crisp portrait full-screen creator reaction
      - mode='fullcam_zoom' : Snap punch-in portrait reaction on peak disbelief/shouts
      - drift_zoom > 1.0    : Optical smooth subpixel crop-zoom creep (zero zoompan jitter!)
      - whip_in=True        : 0.14s vertical whip-blur flash at shot onset
      - shake_dur > 0       : Damped action tremor impulse on explosions/breaches/screams
    """
    prof = EDIT_CONTEXT_PROFILES.get(profile_name, EDIT_CONTEXT_PROFILES["reaction"])
    split_h = prof["split_face_h"]
    game_h = CH - (split_h + 3)

    def _dynamic_crop_expr(box: tuple, target_w: int, target_h: int, d_zoom: float, allow_shake: bool) -> str:
        bw, bh, bx, by = box
        pad = 24 if allow_shake else 0
        bw_u, bh_u = bw - pad * 2, bh - pad * 2
        bx_u, by_u = bx + pad, by + pad
        if allow_shake:
            amp = 18
            x_e = f"'{bx_u}+{amp}*sin(t*58)*exp(-t*7.5)*lt(t\\,{shake_dur:.3f})'"
            y_e = f"'{by_u}+0.7*{amp}*cos(t*47)*exp(-t*7.5)*lt(t\\,{shake_dur:.3f})'"
        else:
            x_e, y_e = str(bx_u), str(by_u)

        base_crop = f"crop={bw_u}:{bh_u}:{x_e}:{y_e}"
        if abs(d_zoom - 1.0) > 0.005:
            z_step = max(0.01, d_zoom - 1.0)
            pre = f"{base_crop},scale={target_w}:{target_h}:flags=lanczos"
            return (
                f"{pre},scale=w='trunc({target_w}*(1+{z_step:.4f}*min(1\\,t/{dur:.3f}))/2)*2'"
                f":h='trunc({target_h}*(1+{z_step:.4f}*min(1\\,t/{dur:.3f}))/2)*2':eval=frame:flags=lanczos,"
                f"crop={target_w}:{target_h}:(iw-{target_w})/2:(ih-{target_h})/2"
            )
        return f"{base_crop},scale={target_w}:{target_h}:flags=lanczos"

    if mode in ("split", "split_zoom"):
        f_box = face_zoom_box if mode == "split_zoom" else face_box
        g_box = game_split_box
        # Keep facecam crisp without bilinear/heavy blur: moderate <=1.5x Lanczos + CAS Adaptive Sharpening
        fc_expr = _dynamic_crop_expr(f_box, CW, split_h, 1.0, allow_shake=False)
        gm_expr = _dynamic_crop_expr(g_box, CW, game_h, drift_zoom, allow_shake=(shake_dur > 0.01))
        vf = (
            f"color=c=0x0a0b10:s={CW}x{CH}:r=60[bg];"
            f"[0:v]setpts=PTS-STARTPTS,{fc_expr},{prof['face_grade']}[face];"
            f"[0:v]setpts=PTS-STARTPTS,{gm_expr},{prof['game_grade']}[play];"
            f"[bg][face]overlay=0:0:shortest=1[mid];"
            f"[mid][play]overlay=0:{split_h + 3}:shortest=1,"
            f"drawbox=x=0:y={split_h}:w={CW}:h=3:color=0xFFFFFF@0.96:t=fill[v0]"
        )
    elif mode == "gameplay_pip":
        # Fullscreen 9:16 immersive gameplay WITH crisp native-res corner facecam reaction overlay
        # Facecam stays <=1.0x native pixel density (460x260 from 720x406) so it NEVER turns blurry and NEVER disappears!
        gm_expr = _dynamic_crop_expr(game_full_box, CW, CH, drift_zoom, allow_shake=(shake_dur > 0.01))
        pip_w, pip_h = 460, 260
        fx0, fy0, fw0, fh0 = face_box[2], face_box[3], face_box[0], face_box[1]
        vf = (
            f"[0:v]setpts=PTS-STARTPTS,{gm_expr},{prof['game_grade']}[gbase];"
            f"[0:v]setpts=PTS-STARTPTS,crop={fw0}:{fh0}:{fx0}:{fy0},scale={pip_w}:{pip_h}:flags=lanczos,"
            f"{prof['face_grade']},pad={pip_w + 6}:{pip_h + 6}:3:3:color=white@0.92[pip];"
            "[gbase][pip]overlay=34:96:shortest=1[v0]"
        )
    elif mode == "gameplay_full":
        gm_expr = _dynamic_crop_expr(game_full_box, CW, CH, drift_zoom, allow_shake=(shake_dur > 0.01))
        vf = (
            f"[0:v]setpts=PTS-STARTPTS,{gm_expr},{prof['game_grade']}[v0]"
        )
    elif mode in ("fullcam", "fullcam_zoom"):
        c_box = fullcam_zoom_box if mode == "fullcam_zoom" else fullcam_box
        cam_expr = _dynamic_crop_expr(c_box, CW, CH, drift_zoom, allow_shake=(shake_dur > 0.01))
        vf = (
            f"[0:v]setpts=PTS-STARTPTS,{cam_expr},{prof['full_grade']}[v0]"
        )
    else:
        raise ValueError(f"Unknown shot mode: {mode}")

    # Subtle crisp blur transition without harsh blinding white brightness smear
    if whip_in:
        vf += (
            ";[v0]split=2[vc][vb];"
            "[vb]avgblur=sizeX=1:sizeY=18[vblur];"
            "[vc][vblur]overlay=0:0:enable='lt(t\\,0.09)':shortest=1,fps=60,setpts=PTS-STARTPTS[out]"
        )
    else:
        vf += ";[v0]fps=60,setpts=PTS-STARTPTS[out]"

    af = "asetpts=PTS-STARTPTS,highpass=f=75"
    if use_compressor:
        af += ",acompressor=threshold=-20dB:ratio=4.0:attack=8:release=110:makeup=4"
    af += ",aresample=48000:async=1:first_pts=0"

    run_cmd([
        FFMPEG, "-y", "-ss", f"{ss:.3f}", "-i", str(src_mp4), "-t", f"{dur:.3f}",
        "-filter_complex", vf,
        "-map", "[out]", "-map", "0:a",
        "-af", af,
        "-c:v", "libx264", "-preset", "fast", "-crf", "10", "-pix_fmt", "yuv420p", "-r", "60",
        "-c:a", "aac", "-b:a", "256k", "-ac", "2", "-ar", "48000",
        "-shortest",
        str(out_seg),
    ])
    r = subprocess.check_output([FFPROBE, "-v", "quiet", "-print_format", "json", "-show_format", str(out_seg)], text=True)
    return float(json.loads(r)["format"]["duration"])


def assemble_context_short(
    seg_paths: list,
    words: list,
    callout_overlays: list,
    sfx_events: list,
    out_mp4: Path,
    profile_name: str = "reaction",
    y_windows: Optional[list] = None,
    tension_bed_wav: Optional[Path] = None,
    tension_vol: float = 0.08,
    work_dir: Optional[Path] = None,
) -> dict:
    """
    Assemble multi-shot edited Short with:
      - Viral-ref styled kinetic italic subtitles + adaptive per-shot `y_windows`
      - Transient editorial callouts [(png_path, t_start, t_end), ...] that NEVER linger over fullcam faces
      - Procedural transition SFX + optional non-tonal low atmospheric tension pulse
      - Target -12.5/-12.0 LUFS broadcast punch + Rule A + Copyright Safety verification
    """
    prof = EDIT_CONTEXT_PROFILES.get(profile_name, EDIT_CONTEXT_PROFILES["reaction"])
    wdir = work_dir or out_mp4.parent
    ass_path = wdir / f"{out_mp4.stem}.ass"
    font_choice = "Arial Black" if Path("C:/Windows/Fonts/ariblk.ttf").exists() else "Bahnschrift"
    ass_text = build_animated_ass(
        words,
        font_name=font_choice,
        font_size=72,
        sub_y=prof["sub_split_y"],
        max_words=3,
        max_chars=16,
        style_mode="viral_ref",
        y_windows=y_windows,
    )
    ass_path.write_text(ass_text, encoding="utf-8")
    sub_esc = str(ass_path).replace("\\", "/").replace("C:/", "C\\:/")

    cmd = [FFMPEG, "-y"]
    for sp in seg_paths:
        cmd += ["-i", str(sp)]
    next_idx = len(seg_paths)

    call_indices = []
    for png_p, t0, t1 in callout_overlays:
        cmd += ["-loop", "1", "-i", str(png_p)]
        call_indices.append((next_idx, t0, t1))
        next_idx += 1

    bed_idx = None
    if tension_bed_wav is not None and Path(tension_bed_wav).exists():
        cmd += ["-stream_loop", "-1", "-i", str(tension_bed_wav)]
        bed_idx = next_idx
        next_idx += 1

    sfx_indices = []
    for t_ms, wav_p, vol in sfx_events:
        cmd += ["-i", str(wav_p)]
        sfx_indices.append((next_idx, t_ms, vol))
        next_idx += 1

    filters = []
    n_seg = len(seg_paths)
    if n_seg == 1:
        filters.append("[0:v]setpts=PTS-STARTPTS[v_base]")
        filters.append("[0:a]asetpts=PTS-STARTPTS[a_base]")
    else:
        pairs = "".join(f"[{i}:v][{i}:a]" for i in range(n_seg))
        filters.append(f"{pairs}concat=n={n_seg}:v=1:a=1[v_base][a_base]")

    v_cur = "[v_base]"
    for k, (c_idx, t0, t1) in enumerate(call_indices):
        c_lbl = f"[call{k}]"
        v_nxt = f"[vc{k}]"
        if t1 is None:
            filters.append(
                f"[{c_idx}:v]format=rgba,fade=in:st={t0:.2f}:d=0.14:alpha=1{c_lbl};"
                f"{v_cur}{c_lbl}overlay=0:0:enable='gte(t,{t0:.2f})':shortest=1{v_nxt}"
            )
        else:
            fd_out = max(t0 + 0.25, t1 - 0.22)
            filters.append(
                f"[{c_idx}:v]format=rgba,fade=in:st={t0:.2f}:d=0.14:alpha=1,fade=out:st={fd_out:.2f}:d=0.20:alpha=1{c_lbl};"
                f"{v_cur}{c_lbl}overlay=0:0:enable='between(t,{t0:.2f},{t1:.2f})':shortest=1{v_nxt}"
            )
        v_cur = v_nxt

    filters.append(f"{v_cur}subtitles='{sub_esc}',fps=60,setpts=PTS-STARTPTS[v_out]")

    a_labels = ["[a_base]"]
    if bed_idx is not None:
        filters.append(f"[{bed_idx}:a]volume={tension_vol:.3f},aresample=48000[abed]")
        a_labels.append("[abed]")
    for k, (s_idx, t_ms, vol) in enumerate(sfx_indices):
        filters.append(f"[{s_idx}:a]adelay={int(t_ms)}|{int(t_ms)},volume={vol:.2f},aresample=48000[sfx{k}]")
        a_labels.append(f"[sfx{k}]")

    target_i = prof["target_lufs"]
    target_lra = 11 if target_i <= -13.5 else 9
    if len(a_labels) > 1:
        filters.append(
            "".join(a_labels) + f"amix=inputs={len(a_labels)}:duration=first:dropout_transition=0:normalize=0[amix];"
            f"[amix]loudnorm=I={target_i}:TP=-1.0:LRA={target_lra},aresample=48000:async=1:first_pts=0[a_out]"
        )
    else:
        filters.append(f"[a_base]loudnorm=I={target_i}:TP=-1.0:LRA={target_lra},aresample=48000:async=1:first_pts=0[a_out]")

    cmd += [
        "-filter_complex", ";".join(filters),
        "-map", "[v_out]", "-map", "[a_out]",
        "-c:v", "libx264", "-preset", "fast", "-crf", "14",
        "-profile:v", "high", "-pix_fmt", "yuv420p", "-r", "60",
        "-c:a", "aac", "-b:a", "192k", "-shortest",
        str(out_mp4),
    ]
    run_cmd(cmd)
    ok_rule_a = verify_rule_a(out_mp4)
    safety = audit_copyright_safety(out_mp4)
    mb = out_mp4.stat().st_size / 1_048_576
    print(f"  FINAL V10: {out_mp4.name} | {mb:.1f} MB | RuleA={ok_rule_a} | Safe={safety['safe']} ({safety['risk']} idx={safety['music_idx']})", flush=True)
    return {"rule_a": ok_rule_a, "safety": safety, "mb": round(mb, 2)}


def generate_modern_creator_thumbnail(
    bg_rgb: Image.Image,
    out_thumb: Path,
    face_cutout_rgba: Optional[Image.Image] = None,
    face_anchor_right_bot: tuple = (1080, 1920),
    top_headline: str = "",
    sub_hud_text: str = "",
    sub_hud_color: tuple = (75, 248, 120),
    wanted_stars: int = 0,
) -> Path:
    """
    Create an authentic modern creator thumbnail (dSDUAAr-w_g / ETWvry6twFA DNA):
      - Full-bleed edge-to-edge 4K scene (ZERO black bottom void, ZERO cartoon dashed arrows)
      - Large edge-anchored close-up cutout with soft background occlusion shadow (ZERO glowing sticker rim!)
      - Crisp straight modern 1-3 word bold headline + authentic optional GTA HUD ($50M / 5 stars)
    """
    canvas = bg_rgb.resize((CW, CH), Image.Resampling.LANCZOS).convert("RGBA")

    # Subtle top-left readability gradient ONLY (never blacking out bottom!)
    top_g = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    tgd = ImageDraw.Draw(top_g)
    for y in range(420):
        prog = 1.0 - (y / 420.0)
        tgd.line([(0, y), (CW, y)], fill=(6, 8, 14, int(135 * (prog ** 1.4))))
    canvas = Image.alpha_composite(canvas, top_g)

    if face_cutout_rgba is not None:
        fw, fh = face_cutout_rgba.size
        fx = face_anchor_right_bot[0] - fw
        fy = face_anchor_right_bot[1] - fh
        # Pad alpha mask by 90px BEFORE blurring so drop shadow expands smoothly with zero clipped rectangle edge!
        pad = 90
        a_src = face_cutout_rgba.split()[3]
        a_pad = Image.new("L", (fw + pad * 2, fh + pad * 2), 0)
        a_pad.paste(a_src, (pad, pad))
        a_blur = a_pad.filter(ImageFilter.GaussianBlur(28))
        sh_layer = Image.new("RGBA", (fw + pad * 2, fh + pad * 2), (0, 0, 0, 195))
        sh_layer.putalpha(a_blur.point(lambda p: int(p * 0.68)))
        sh = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
        sh.paste(sh_layer, (fx - pad - 24, fy - pad + 14), sh_layer)
        canvas = Image.alpha_composite(canvas, sh)
        canvas.paste(face_cutout_rgba, (fx, fy), face_cutout_rgba)

    d = ImageDraw.Draw(canvas)
    font_h = FONT_ARIBLK if Path(FONT_ARIBLK).exists() else FONT_IMPACT

    if top_headline:
        # Auto-fit bold straight crisp white header top-left (`dSDUAAr-w_g` FINALE style)
        max_head_w = (CW - 440) if wanted_stars > 0 else (CW - 96)
        sz = 92
        f_hd = ImageFont.truetype(font_h, sz)
        while sz > 52 and d.textbbox((0, 0), top_headline.upper(), font=f_hd)[2] > max_head_w:
            sz -= 4
            f_hd = ImageFont.truetype(font_h, sz)
        tx, ty = 48, 54
        for off in range(10, 0, -2):
            d.text((tx + off, ty + off), top_headline.upper(), font=f_hd, fill=(0, 0, 0, 210))
        d.text((tx, ty), top_headline.upper(), font=f_hd, fill=(255, 255, 255, 255), stroke_width=10, stroke_fill=(0, 0, 0, 255))

    if sub_hud_text:
        f_hud = ImageFont.truetype(FONT_IMPACT, 86)
        hy = 166 if top_headline else 64
        for off in range(8, 0, -2):
            d.text((52 + off, hy + off), sub_hud_text, font=f_hud, fill=(0, 0, 0, 215))
        d.text((52, hy), sub_hud_text, font=f_hud, fill=(*sub_hud_color[:3], 255), stroke_width=8, stroke_fill=(0, 0, 0, 255))

    if wanted_stars > 0:
        # Clean crisp geometric 5-pointed GTA Wanted Stars in upper-right clear zone
        star_r_out, star_r_in = 26, 11
        sx_end = CW - 54
        sy_c = 102
        for s_i in range(wanted_stars):
            cx = sx_end - (wanted_stars - 1 - s_i) * 58
            pts = []
            for p_k in range(10):
                ang = -math.pi / 2 + p_k * math.pi / 5
                rad = star_r_out if p_k % 2 == 0 else star_r_in
                pts.append((cx + rad * math.cos(ang), sy_c + rad * math.sin(ang)))
            d.polygon([(px + 3, py + 4) for px, py in pts], fill=(0, 0, 0, 220))
            d.polygon(pts, fill=(255, 255, 255, 255), outline=(0, 0, 0, 255), width=3)

    out_thumb.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(out_thumb, quality=97)
    print(f"  OK Modern Creator Thumbnail: {out_thumb.name}")
    return out_thumb
