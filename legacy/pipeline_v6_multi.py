"""
Viral Shorts Pipeline V6 - Multi-Video Funny Edition
=====================================================
Processes 3 YouTube VODs (Speed & Kai Cenat) into 9 high-energy,
comedy-focused, viral 9:16 Shorts with:
  1. Extra-large creator facecam (1000x484 / 850x520) dominating top zone (y=0..520)
  2. Zero-bar 3:4 gameplay on bottom (y=520..1920)
  3. Word-by-word Hormozi Karaoke Subtitles with high accuracy & Electric Yellow pop
  4. Zero audio-video drift (Rule A)
  5. High-CTR thumbnail extraction for every short
"""

import subprocess
import json
import os
import sys
import shutil
import re
import textwrap
from pathlib import Path
from dataclasses import dataclass
from typing import List, Tuple
import numpy as np

# ─── PATHS ───────────────────────────────────────────────────────────────────
FFMPEG_BIN = r"C:\Users\premc\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.0.2-full_build\bin"
FFMPEG = str(Path(FFMPEG_BIN) / "ffmpeg.exe")
FFPROBE = str(Path(FFMPEG_BIN) / "ffprobe.exe")
OUTPUT_DIR = Path(r"C:\Users\premc\Videos\Shorts")
THUMBNAIL_DIR = OUTPUT_DIR / "thumbnails"
WORK_DIR = OUTPUT_DIR / "work_v6"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
THUMBNAIL_DIR.mkdir(parents=True, exist_ok=True)
WORK_DIR.mkdir(parents=True, exist_ok=True)

# ─── CONSTANTS ───────────────────────────────────────────────────────────────
CANVAS_W, CANVAS_H = 1080, 1920
FONT_NAME = "Impact"
FONT_SIZE = 72
CLIP_DURATION = 55
SUB_Y = 950

# ─── CLIP TARGETS ───────────────────────────────────────────────────────────
TARGETS = [
    # --- VIDEO 1: IShowSpeed Early Access GTA 6 ---
    {
        "url": "https://www.youtube.com/watch?v=qSyo5d-dVzA",
        "video_tag": "v1_speed_early",
        "creator": "speed",
        "facecam_crop": "crop=390:185:0:465",
        "facecam_scale": "scale=1020:484",
        "facecam_pos": "overlay=30:18",
        "gameplay_crop": "crop=1440:1080:400:0",
        "gameplay_scale": "scale=1080:1400",
        "gameplay_pos": "overlay=0:520",
        "clips": [
            {
                "id": "c1",
                "start": 36400, "end": 36455,
                "title": "SPEED GETS ARRESTED BY GTA 6 POLICE! 💀🚨 #shorts #gta6 #ishowspeed",
                "hook": "SPEED GETS ARRESTED",
            },
            {
                "id": "c2",
                "start": 320, "end": 375,
                "title": "SPEED WAITED HIS ENTIRE LIFE FOR THIS MOMENT! 😭🔥 #shorts #gta6 #ishowspeed",
                "hook": "WAITING MY WHOLE LIFE",
            },
            {
                "id": "c3",
                "start": 33380, "end": 33435,
                "title": "SPEED FAILS THE HEIST & RAGES AT CHAT! 🤬💥 #shorts #gta6 #ishowspeed",
                "hook": "MISSION FAILED RAGE",
            },
        ],
    },
    # --- VIDEO 2: IShowSpeed Day 2 GTA 6 ---
    {
        "url": "https://www.youtube.com/watch?v=hwSg39yIBGU",
        "video_tag": "v2_speed_day2",
        "creator": "speed",
        "facecam_crop": "crop=390:185:0:465",
        "facecam_scale": "scale=1020:484",
        "facecam_pos": "overlay=30:18",
        "gameplay_crop": "crop=1440:1080:400:0",
        "gameplay_scale": "scale=1080:1400",
        "gameplay_pos": "overlay=0:520",
        "clips": [
            {
                "id": "c1",
                "start": 44100, "end": 44155,
                "title": "SPEED TRIES TO STEAL A CHICKEN IN GTA 6! 🐔🤣 #shorts #gta6 #ishowspeed",
                "hook": "GIVE ME A CHICKEN",
            },
            {
                "id": "c2",
                "start": 24370, "end": 24425,
                "title": "SPEED FINDS A FOOTBALL IN VICE CITY! (SIUUU) ⚽️🐐 #shorts #gta6 #ishowspeed",
                "hook": "RONALDO IN GTA 6",
            },
            {
                "id": "c3",
                "start": 61350, "end": 61405,
                "title": "SPEED SAVES AN NPC FROM GETTING RUN OVER! 😱🚂 #shorts #gta6 #ishowspeed",
                "hook": "GET OFF THE TRACKS",
            },
        ],
    },
    # --- VIDEO 3: Kai Cenat Day 1 GTA 6 ---
    {
        "url": "https://www.youtube.com/watch?v=H-4PyJlhI9g",
        "video_tag": "v3_kai_day1",
        "creator": "kai",
        "facecam_crop": "crop=480:310:1420:750",
        "facecam_scale": "scale=850:520",
        "facecam_pos": "overlay=115:0",
        "gameplay_crop": "crop=1440:1080:0:0",
        "gameplay_scale": "scale=1080:1400",
        "gameplay_pos": "overlay=0:520",
        "clips": [
            {
                "id": "c1",
                "start": 7810, "end": 7865,
                "title": "KAI CENAT'S FIRST GTA 6 POLICE CHASE! 🚨😂 #shorts #gta6 #kaicenat",
                "hook": "KAI FIRST 5-STAR CHASE",
            },
            {
                "id": "c2",
                "start": 2930, "end": 2985,
                "title": "KAI CENAT ENCOUNTERS CRAZY VICE CITY NPC! 💀🌴 #shorts #gta6 #kaicenat",
                "hook": "WEIRDEST GTA 6 NPC",
            },
            {
                "id": "c3",
                "start": 11000, "end": 11055,
                "title": "KAI CENAT REACTS TO CRAZY GTA 6 COMBAT! 🤯💥 #shorts #gta6 #kaicenat",
                "hook": "KAI REACTS TO COMBAT",
            },
        ],
    },
]

PROPER_NOUNS = {
    "ishowspeed": "IShowSpeed", "speed": "Speed", "gta": "GTA", "gta6": "GTA 6",
    "rockstar": "Rockstar", "lucia": "Lucia", "jason": "Jason", "trevor": "Trevor",
    "michael": "Michael", "franklin": "Franklin", "chat": "Chat", "kai": "Kai",
    "cenat": "Cenat", "vice": "Vice", "city": "City", "ronaldo": "Ronaldo",
    "siuuu": "SIUUU", "siu": "SIU", "busted": "BUSTED", "wasted": "WASTED",
}

HALLUCINATION_TOKENS = re.compile(
    r"\[(Music|Applause|Laughter|BLANK_AUDIO|silence|noise)\]", re.IGNORECASE
)

# ─── UTILITIES ───────────────────────────────────────────────────────────────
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

# ─── HORMOZI KARAOKE SUBTITLES (RULE C) ──────────────────────────────────────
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

    # Group into 3-word chunks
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

# ─── TRANSCRIPTION ────────────────────────────────────────────────────────────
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

# ─── FILTER GRAPH BUILDER ─────────────────────────────────────────────────────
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
        # 2. Enlarged facecam
        f"[0:v]{fc_crop},{fc_scale},setpts=PTS-STARTPTS[face];"
        # 3. Gameplay window
        f"[0:v]{gp_crop},{gp_scale},setpts=PTS-STARTPTS[play];"
        # 4. Compose
        f"[bg][face]{fc_pos}[mid];"
        f"[mid][play]{gp_pos},"
        f"subtitles='{sub_esc}',"
        "setpts=PTS-STARTPTS[out]"
    )

# ─── MAIN ORCHESTRATOR ────────────────────────────────────────────────────────
def main():
    from faster_whisper import WhisperModel
    print("=" * 65)
    print("  VIRAL SHORTS PIPELINE V6 - 3 VIDEOS x 3 CLIPS = 9 DELIVERABLES")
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
            hook = clip["hook"]
            out_name = f"{v_tag}_{cid}_{start_s}s-{end_s}s.mp4"
            out_mp4 = OUTPUT_DIR / out_name
            thumb_name = f"{v_tag}_{cid}_thumb.jpg"
            thumb_path = THUMBNAIL_DIR / thumb_name
            raw_mp4 = WORK_DIR / f"raw_{v_tag}_{cid}.mp4"
            sub_ass = WORK_DIR / f"sub_{v_tag}_{cid}.ass"

            print(f"\n--- Clip {v_idx}.{c_idx}/9: [{hook}] ({start_s}s–{end_s}s) ---")

            # 1. Download clip slice (AV1/Opus preferred)
            print(f"  Downloading slice ({start_s}s–{end_s}s)...")
            run_cmd([
                "yt-dlp",
                "--download-sections", f"*{start_s}-{end_s}",
                "-f", "399+251/303+251/bv*[height<=1080]+ba",
                "--merge-output-format", "mp4",
                "-o", str(raw_mp4),
                v_url
            ])

            # 2. Transcribe with Whisper small
            print("  Transcribing audio with Whisper small...")
            pcm = pcm_from_file(raw_mp4, sr=16000)
            vocab_prompt = f"GTA 6, Vice City, {creator.capitalize()}, Lucia, Jason, cops, busted, insane, bro, chat, screaming"
            words = transcribe_audio(pcm, model, vocab_prompt)
            print(f"     Transcribed {len(words)} words.")

            # 3. Generate ASS subtitles
            ass_content = build_ass(words, sub_y=SUB_Y)
            sub_ass.write_text(ass_content, encoding="utf-8")

            # 4. Render 9:16 vertical short
            print(f"  Rendering 1080x1920 Short ({out_name})...")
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

            # 5. Extract high-CTR thumbnail frame at t=15s (peak expression)
            print(f"  Extracting high-CTR thumbnail: {thumb_name}...")
            run_cmd([
                FFMPEG, "-y",
                "-ss", "00:00:15",
                "-i", str(out_mp4),
                "-vframes", "1",
                "-q:v", "2",
                str(thumb_path)
            ])

            # 6. Verify Rule A
            verify_rule_a(out_mp4)
            size_mb = out_mp4.stat().st_size / 1_048_576
            print(f"  ✓ COMPLETE: {out_name} ({size_mb:.1f} MB)")

            all_deliverables.append({
                "file": out_name,
                "size_mb": round(size_mb, 1),
                "duration": CLIP_DURATION,
                "title": title,
                "thumbnail": str(thumb_path),
                "hook": hook
            })

    # Workspace Cleanup
    print("\n[Cleanup] Purging temporary work directory...")
    shutil.rmtree(WORK_DIR, ignore_errors=True)

    print("\n" + "=" * 65)
    print("  ALL 9 VIRAL SHORTS & THUMBNAILS COMPLETED SUCCESSFULLY!")
    print("=" * 65)
    for d in all_deliverables:
        print(f"  • {d['file']} ({d['size_mb']} MB)")
        print(f"    Title: {d['title']}")
        print(f"    Thumbnail: {d['thumbnail']}\n")

if __name__ == "__main__":
    main()
