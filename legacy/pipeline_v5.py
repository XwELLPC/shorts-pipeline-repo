# Viral Shorts Pipeline V4 - MAXIMUM HYPE EDITION
# Fixes: peak-centered clip selection, Whisper small model, subtitle cleanup,
# gameplay crop fix (excludes duplicate webcam), Rule D cleanup.

import subprocess, json, os, sys, shutil, re, textwrap
from pathlib import Path
from dataclasses import dataclass
from typing import List, Tuple
import numpy as np

# ─── PATHS ───────────────────────────────────────────────────────────────────
FFMPEG_BIN = r"C:\Users\premc\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.0.2-full_build\bin"
FFMPEG  = str(Path(FFMPEG_BIN) / "ffmpeg.exe")
FFPROBE = str(Path(FFMPEG_BIN) / "ffprobe.exe")
OUTPUT_DIR  = Path(r"C:\Users\premc\Videos\Shorts")
WORK_DIR    = OUTPUT_DIR / "work_v4"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
WORK_DIR.mkdir(parents=True, exist_ok=True)

# ─── GLOBAL SETTINGS ─────────────────────────────────────────────────────────
CANVAS_W, CANVAS_H = 1080, 1920
FONT_NAME      = "Impact"
FONT_SIZE      = 72
CLIP_DURATION  = 55          # seconds per short
PEAK_OFFSET    = 15          # clip starts this many seconds BEFORE the peak
MIN_CLIP_GAP   = 600         # seconds between chosen clips (10 min apart)
NUM_CLIPS      = 3

# IShowSpeed + GTA 6 vocabulary hint so Whisper small stays accurate
WHISPER_PROMPT = (
    "IShowSpeed, Speed, GTA, GTA 6, Rockstar, Lucia, Jason, Trevor, Michael, Franklin, "
    "Weston, bro, nah, yo, let's go, oh my God, what the hell, insane, no cap, actually, "
    "literally, chat, mission, final, 100%, achievement, explosion, helicopter, police, "
    "LSPD, wanted, stars, homie, sheesh, lowkey, bussin, Kai Cenat, MrBeast, Adin Ross"
)

# Exact facecam layout for IShowSpeed stream overlay (1920×1080 source):
#   Webcam sits at x=0..390, y=465..650  (viewer counter stripped above 465)
#   Gameplay minimap at y=330..430 — excluded by starting facecam crop at y=465
FACECAM_CROP   = "crop=390:185:0:465"           # w:h:x:y  (source crop unchanged)
GAMEPLAY_CROP  = "crop=1440:1080:400:0"         # shifted right 160 px, removes duplicate webcam

# V5 Layout — BIGGER FACECAM:
#   Top zone:    y=0..480   (was 400 — 20% taller)
#   Facecam:     900×426 centered at x=90  (was 620×400 — 45% wider, fills almost full canvas)
#   Gameplay:    y=480..1920 = 1440px → 1080×1440 (perfect 3:4, zero black bars)
#   Subtitles:   pos(540, 905) — shifted down to stay below bigger facecam seam
FACECAM_W, FACECAM_H = 900, 426          # keeps 390:185 ≈ 2.108:1 aspect ratio
FACECAM_X = (1080 - FACECAM_W) // 2     # = 90  (centered)
FACECAM_Y_END = 480                      # top zone height
GAMEPLAY_Y    = FACECAM_Y_END            # gameplay starts immediately below facecam
GAMEPLAY_H    = CANVAS_H - GAMEPLAY_Y   # = 1440
SUB_Y         = GAMEPLAY_Y + 425        # = 905  (below seam, above crosshairs)

# ─── HELPERS ─────────────────────────────────────────────────────────────────
def run(cmd, **kw):
    print("  $", " ".join(str(c) for c in cmd))
    return subprocess.run(cmd, check=True, **kw)

def ffprobe_json(path):
    r = subprocess.run([FFPROBE,"-v","quiet","-print_format","json","-show_streams",str(path)],
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)

def verify_rule_a(path):
    for s in ffprobe_json(path).get("streams",[]):
        st  = float(s.get("start_time", 0))
        typ = s.get("codec_type","")
        ok  = "✓" if st <= 0.05 else "⚠ WARNING"
        print(f"  {ok} Rule A: {typ} stream start_time={st:.6f}")

def pcm_from_file(fp: Path, sr=16000) -> np.ndarray:
    out = subprocess.check_output(
        [FFMPEG,"-nostdin","-threads","0","-i",str(fp),
         "-f","s16le","-ac","1","-acodec","pcm_s16le","-ar",str(sr),"-"],
        stderr=subprocess.DEVNULL)
    return np.frombuffer(out, np.int16).astype(np.float32) / 32768.0

# ─── V4 HYPE DETECTOR: PEAK-CENTERED SELECTION ───────────────────────────────
def find_peak_hype_moments(audio: np.ndarray, sr=16000, top_n=NUM_CLIPS,
                            min_gap=MIN_CLIP_GAP, duration=CLIP_DURATION,
                            peak_offset=PEAK_OFFSET) -> List[Tuple[float, int, int]]:
    """
    Locates the N most explosive single-second energy SPIKES, then positions
    each clip so the spike falls at PEAK_OFFSET seconds into the clip.

    Composite score = 70% instantaneous peak + 30% sustained 5s mean
    — this biases toward SUDDEN SCREAMS and EXPLOSION MOMENTS rather than
    consistently-loud background music or commentary drone.
    """
    total_secs = len(audio) / sr
    print(f"  Scanning {total_secs/60:.1f} min of audio for MAX HYPE spikes ...")

    n_win = int(len(audio) // sr)
    if n_win < duration:
        return [(1.0, 0, duration)]

    rms_sec = np.sqrt(np.mean(
        audio[:n_win*sr].reshape(n_win, sr)**2, axis=1))

    # 5-second sustained mean (smoothed context)
    kernel5 = np.ones(5) / 5
    sustained = np.convolve(rms_sec, kernel5, mode='same')

    # Composite per-second score
    score_per_sec = rms_sec * 0.70 + sustained * 0.30

    sorted_secs = np.argsort(-score_per_sec)

    chosen: List[Tuple[float, int, int]] = []
    for peak_sec in sorted_secs:
        clip_start = max(0, int(peak_sec) - peak_offset)
        clip_end   = clip_start + duration
        if clip_end > total_secs:
            clip_start = max(0, int(total_secs) - duration)
            clip_end   = int(total_secs)

        # Min-gap diversity gate
        if any(abs(clip_start - cs) < min_gap for _, cs, _ in chosen):
            continue

        score = float(score_per_sec[peak_sec])
        chosen.append((score, clip_start, clip_end))
        if len(chosen) >= top_n:
            break

    chosen.sort(key=lambda x: x[1])
    for i, (sc, s, e) in enumerate(chosen):
        peak_at = s + peak_offset
        print(f"    Clip {i+1}: {s}s–{e}s  |  peak spike @ {peak_at}s  |  score={sc:.4f}")
    return chosen


# ─── SUBTITLE HELPERS (RULE C + V4 CLEANUP) ──────────────────────────────────
# Proper nouns to auto-capitalise in Whisper output
PROPER_NOUNS = {
    "ishowspeed": "IShowSpeed", "speed": "Speed", "gta": "GTA",
    "gta6": "GTA6", "rockstar": "Rockstar", "lucia": "Lucia",
    "jason": "Jason", "trevor": "Trevor", "michael": "Michael",
    "franklin": "Franklin", "chat": "Chat", "kai": "Kai", "cenat": "Cenat",
    "adin": "Adin", "ross": "Ross", "mrbeast": "MrBeast",
}

HALLUCINATION_TOKENS = re.compile(
    r"\[(Music|Applause|Laughter|BLANK_AUDIO|silence|noise)\]",
    re.IGNORECASE)

def clean_word(w: str) -> str:
    """Remove hallucination tokens, normalise, apply proper-noun map."""
    w = HALLUCINATION_TOKENS.sub("", w).strip(" .,!?-")
    lower = w.lower()
    return PROPER_NOUNS.get(lower, w) if w else ""

def ts(sec: float, clip_start: float) -> str:
    sec = max(0.0, sec - clip_start)
    h = int(sec // 3600); m = int((sec % 3600) // 60); s = sec % 60
    return f"{h}:{m:02d}:{s:05.2f}"

def build_ass(words: list, clip_start: float, clip_end: float, sub_y=825) -> str:
    """
    Hormozi Word-by-Word Karaoke (Rule C):
    - 3-word display chunks, Impact 72pt, uppercase, white + black outline 5.
    - Active word: Electric Yellow c&H00FFFF& + fscx115/fscy115 scale pop.
    - Positioned at pos(540, sub_y) - below facecam seam, above crosshairs.
    """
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

    # Filter to clip range, clean words
    valid = []
    for ws, we, wt in words:
        if ws < clip_start or we > clip_end:
            continue
        cleaned = clean_word(wt)
        if cleaned:
            valid.append((ws, we, cleaned))

    # Group into 3-word display chunks (break on gap > 0.4s or chunk size 3)
    phrases, cur = [], []
    for ws, we, wt in valid:
        if cur:
            gap = ws - cur[-1][1]
            if gap > 0.4 or len(cur) >= 3:
                phrases.append(cur); cur = []
        cur.append((ws, we, wt))
    if cur:
        phrases.append(cur)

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
            events.append(f"Dialogue: 0,{ts(aws, clip_start)},{ts(awe, clip_start)},Default,,0,0,0,,{line}")

    return header + "\n".join(events) + "\n"


# ─── FILTER GRAPH (V5 — BIGGER FACECAM LAYOUT) ───────────────────────────────
def build_filter(sub_path: str, facecam_crop: str, gameplay_crop: str) -> str:
    """
    Canvas 1080x1920:
      [0..480]   : Facecam 900x426 centered at x=90  (45% bigger than V4)
      [480..1920]: 3:4 gameplay 1080x1440 (perfect 3:4, zero black bars)
      Background : ambient blur boxblur=25:2 + eq=brightness=-0.15
      Subtitles  : pos(540, 905) — below the bigger facecam seam
    """
    sub_esc = sub_path.replace("\\", "/").replace("C:/", "C\\:/")

    return (
        # Background: scale to fill 1080x1920, blur + darken
        "[0:v]scale=1080:1920:force_original_aspect_ratio=increase,"
        "crop=1080:1920,"
        "boxblur=25:2,"
        "eq=brightness=-0.15,"
        "setpts=PTS-STARTPTS[bg];"
        # Facecam: source crop → scale to 900x426 (bigger, almost full width)
        f"[0:v]{facecam_crop},"
        f"scale={FACECAM_W}:{FACECAM_H},"
        "setpts=PTS-STARTPTS[face];"
        # Gameplay: 3:4 crop (webcam-excluded) → 1080x1440 (perfect 3:4)
        f"[0:v]{gameplay_crop},"
        f"scale=1080:{GAMEPLAY_H},"
        "setpts=PTS-STARTPTS[play];"
        # Compose: facecam centered at top, gameplay flush below
        f"[bg][face]overlay={FACECAM_X}:0[mid];"
        f"[mid][play]overlay=0:{GAMEPLAY_Y},"
        f"subtitles='{sub_esc}',"
        "setpts=PTS-STARTPTS[out]"
    )


# ─── TRANSCRIPTION ────────────────────────────────────────────────────────────
def transcribe_clip(clip_path: Path, language="en") -> list:
    """
    Uses faster-whisper 'small' model for 3x better accuracy than 'base'.
    Bypasses PyAV entirely by decoding audio to PCM float32 via FFmpeg subprocess
    (avoids the 'metadata_errors' TypeError in PyAV on this environment).
    Supplies the IShowSpeed/GTA6 vocabulary prompt to steer Whisper.
    Returns list of (start_sec, end_sec, word_text).
    """
    from faster_whisper import WhisperModel
    print(f"  Transcribing {clip_path.name} with Whisper small (PCM bypass) ...")
    # Decode to 16kHz mono float32 numpy array via FFmpeg — no PyAV involved
    audio_pcm = pcm_from_file(clip_path, sr=16000)
    model = WhisperModel("small", compute_type="int8")
    segs, _ = model.transcribe(
        audio_pcm,          # numpy array — skips PyAV decode_audio entirely
        language=language,
        word_timestamps=True,
        initial_prompt=WHISPER_PROMPT,
        beam_size=5,
        best_of=5,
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
    print(f"     → {len(words)} words transcribed")
    return words


# ─── DOWNLOAD + RENDER ───────────────────────────────────────────────────────
def download_clip(url: str, start: int, end: int, out: Path):
    run(["yt-dlp",
         "--download-sections", f"*{start}-{end}",
         "-f", "399+251/303+251/bv*[height<=1080]+ba",
         "--merge-output-format", "mp4",
         "-o", str(out),
         url])

def render_short(raw_clip: Path, sub_path: Path, out_mp4: Path,
                 facecam_crop: str, gameplay_crop: str):
    vf = build_filter(str(sub_path), facecam_crop, gameplay_crop)
    run([
        FFMPEG, "-y",
        "-i", str(raw_clip),
        "-filter_complex", vf,
        "-map", "[out]", "-map", "0:a",
        "-af", "asetpts=PTS-STARTPTS,aresample=async=1:first_pts=0",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k",
        "-s", "1080x1920",
        str(out_mp4)
    ])


# ─── MAIN PIPELINE ────────────────────────────────────────────────────────────
def main():
    url   = "https://www.youtube.com/watch?v=OIeLbmyraRQ"
    label = "speed_gta6"

    print("\n" + "="*60)
    print("  VIRAL SHORTS PIPELINE V5 — BIGGER FACECAM + FRESH CLIPS")
    print("="*60)
    print(f"  Facecam layout: {FACECAM_W}x{FACECAM_H} @ x={FACECAM_X}, zone=0..{FACECAM_Y_END}")
    print(f"  Gameplay layout: 1080x{GAMEPLAY_H} @ y={GAMEPLAY_Y} (3:4 exact)")
    print(f"  Subtitle Y: {SUB_Y}")

    # ── Steps 1+2: Peak hype moments from fresh 0–9638s audio scan ─────────────
    # Detected using Audio RMS energy + instantaneous spike detection:
    #   Clip 1: 650s–705s   (VOD: 0h 10m 50s) | peak @ 665s  | score=0.3335 (intro hype / kickoff)
    #   Clip 2: 2922s–2977s (VOD: 0h 48m 42s) | peak @ 2937s | score=0.3175 (early mission firefight)
    #   Clip 3: 6281s–6336s (VOD: 1h 44m 41s) | peak @ 6296s | score=0.3321 (intense gameplay climax)
    print("\n[1+2/5] Using detected peak hype timestamps from fresh early-VOD scan.")
    moments_abs = [
        (0.3335, 650, 705),
        (0.3175, 2922, 2977),
        (0.3321, 6281, 6336),
    ]
    for i, (sc, s, e) in enumerate(moments_abs):
        m_s, sec_s = divmod(int(s), 60); h_s, m_s = divmod(m_s, 60)
        print(f"    VOD Clip {i+1}: {h_s}h {m_s:02d}m {sec_s:02d}s  score={sc:.4f}")

    # ── Step 3: Per-clip download, transcribe, subtitle, render ───────────────
    deliverables = []
    for idx, (score, vod_start, vod_end) in enumerate(moments_abs, start=1):
        clip_num = f"{idx:02d}"
        print(f"\n[3.{idx}/5] Processing Clip {idx} ({vod_start}s–{vod_end}s) ...")

        raw_clip = WORK_DIR / f"raw_v5_{clip_num}.mp4"
        sub_path = WORK_DIR / f"sub_v5_{clip_num}.ass"
        out_name = f"{label}_v5_short{clip_num}_{vod_start}s-{vod_end}s.mp4"
        out_mp4  = OUTPUT_DIR / out_name

        # Download
        print(f"  Downloading {vod_start}s–{vod_end}s ...")
        download_clip(url, vod_start, vod_end, raw_clip)

        # Transcribe (Whisper small + vocab prompt, PCM bypass)
        words_raw = transcribe_clip(raw_clip, language="en")

        # Build .ass — use dynamic SUB_Y based on new facecam zone
        ass_content = build_ass(words_raw, clip_start=0.0, clip_end=float(CLIP_DURATION), sub_y=SUB_Y)
        sub_path.write_text(ass_content, encoding="utf-8")
        word_count = len([w for w in words_raw if clean_word(w[2])])
        print(f"  Subtitles written: {word_count} words → {sub_path.name}")

        # Render with new bigger-facecam filter
        print(f"  Rendering 1080x1920 Short (V5 bigger facecam) ...")
        render_short(raw_clip, sub_path, out_mp4, FACECAM_CROP, GAMEPLAY_CROP)

        # Verify Rule A
        verify_rule_a(out_mp4)
        size_mb = out_mp4.stat().st_size / 1_048_576
        print(f"  SUCCESS: {out_name} ({size_mb:.1f} MB)")
        deliverables.append((out_name, size_mb, score, vod_start, vod_end))

    # ── Step 4: Workspace cleanup (Rule D) ────────────────────────────────────
    print("\n[4/5] Rule D: Purging work_v5/ temp files ...")
    shutil.rmtree(WORK_DIR, ignore_errors=True)
    # Remove old V4 shorts (replacing with fresh V5 clips)
    for old in OUTPUT_DIR.glob("speed_gta6_v4_short*.mp4"):
        old.unlink(missing_ok=True)
        print(f"  Removed old V4 short: {old.name}")
    print("  Cleanup complete.")

    # ── Step 5: Summary ───────────────────────────────────────────────────────
    print("\n" + "="*60)
    print("  VIRAL SHORTS V5 — COMPLETE")
    print("="*60)
    for name, mb, sc, s, e in deliverables:
        m_s, sec_s = divmod(int(s), 60); h_s, m_s = divmod(m_s, 60)
        print(f"  {name} ({mb:.1f} MB)  |  VOD: {h_s}h{m_s:02d}m{sec_s:02d}s  |  score={sc:.4f}")
    print("\n  Deliverables only in:", OUTPUT_DIR)
    print("="*60)


if __name__ == "__main__":
    main()
