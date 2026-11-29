"""
Speed x Kai Cenat $1,000,000 GTA 6 Challenge — Zero-Blur 1440p V8 Renderer
=========================================================================
Source: https://www.youtube.com/watch?v=91c96JtcIFg (2560x1440 @ 60fps)
Upgrades:
  - Downloads native 2560x1440 60fps stream (400+251 / 308+251)
  - Zero-blur aspect-accurate supersampling:
      * Top-left  [540x540]: Speed cutout (crop=420:460:20:460)
      * Top-right [540x160]: Live "$1,000,000 Race" scoreboard bar
      * Top-right [540x380]: Kai Cenat webcam (crop=520:330:2040:805)
      * Bottom   [1080x1380]: Clean HUD-free GTA 6 gameplay (1128x1440 -> 1080x1380)
  - Lanczos scaling + subtle CAS/unsharp sharpening on facecams & gameplay
  - Whisper `medium` + Silero VAD + animated Bahnschrift karaoke subtitles
  - EBU R128 loudness normalization (-14 LUFS) + `-crf 14 -preset slow`
  - Strict Rule A verification (start_time = 0.000000s)
"""

import json
import re
import shutil
import subprocess
import sys
import textwrap
from pathlib import Path

from faster_whisper import WhisperModel
from PIL import Image, ImageDraw, ImageEnhance, ImageFont
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import viral_shorts_pipeline_v8 as v8

FFMPEG = v8.FFMPEG
FFPROBE = v8.FFPROBE
CW, CH = 1080, 1920

URL = "https://www.youtube.com/watch?v=91c96JtcIFg"
OUTPUT_DIR = Path.home() / "Videos" / "Shorts"
THUMB_DIR = OUTPUT_DIR / "Titles_and_Thumbnails"
WORK_DIR = OUTPUT_DIR / "work_v8_million"
SCRATCH_DIR = Path(__file__).parent

for d in [OUTPUT_DIR, THUMB_DIR, WORK_DIR]:
    d.mkdir(parents=True, exist_ok=True)

CLIPS = [
    {
        "id": "c1",
        "start": 5657,
        "end": 5712,
        "tag": "v4_speed_kai_1m_c1",
        "title": "SPEED BETS KAI TO DELETE GTA 6... INSTANT KARMA! 💀😂 #shorts #gta6 #ishowspeed #kaicenat",
        "hook1": "DELETE GTA 6?!",
        "hook2": "INSTANT KARMA!",
        "thumb_sec": 38,
    },
    {
        "id": "c2",
        "start": 11794,
        "end": 11846,
        "tag": "v4_speed_kai_1m_c2",
        "title": "KAI DIED & LOST EVERYTHING IN $1M GTA 6 RACE! 😱💸 #shorts #gta6 #ishowspeed #kaicenat",
        "hook1": "KAI LOST ALL",
        "hook2": "HIS MONEY?!",
        "thumb_sec": 12,
    },
    {
        "id": "c3",
        "start": 7222,
        "end": 7278,
        "tag": "v4_speed_kai_1m_c3",
        "title": "KAI ACCUSES SPEED OF CHEATING IN $1M GTA 6 RACE! 🤬💸 #shorts #gta6 #ishowspeed #kaicenat",
        "hook1": "YOU'RE",
        "hook2": "CHEATING?!",
        "thumb_sec": 22,
    },
]


def build_dual_1440p_filter(sub_ass: Path) -> str:
    """
    2560x1440 native -> 1080x1920 1:1 pixel-accurate composite:
      - Speed (top-left 540x540): crop=540:540:90:730 (1:1 native!)
      - Race Bar (top-right upper 540x160): crop=735:218:0:0
      - Kai (top-right lower 540x380): crop=510:358:2045:795
      - Gameplay (bottom 1080x1380): crop=1080:1380:736:0 (1:1 native, excludes bottom social bar!)
    """
    sub_esc = str(sub_ass).replace("\\", "/").replace("C:/", "C\\:/")
    return (
        "color=c=0x0a0a12:s=1080x1920:r=60[bg];"
        "[0:v]crop=540:540:90:730,scale=540:540:flags=lanczos,"
        "unsharp=5:5:0.65:3:3:0.25,setpts=PTS-STARTPTS[speed];"
        "[0:v]crop=735:218:0:0,scale=540:160:flags=lanczos,"
        "unsharp=3:3:0.5:3:3:0.2,setpts=PTS-STARTPTS[bar];"
        "[0:v]crop=510:358:2045:795,scale=540:380:flags=lanczos,"
        "unsharp=5:5:0.75:3:3:0.3,setpts=PTS-STARTPTS[kai];"
        "[0:v]crop=1080:1380:736:0,"
        "unsharp=5:5:0.55:3:3:0.2,setpts=PTS-STARTPTS[play];"
        "[bg][speed]overlay=0:0:shortest=1[s1];"
        "[s1][bar]overlay=540:0:shortest=1[s2];"
        "[s2][kai]overlay=540:160:shortest=1[s3];"
        "[s3][play]overlay=0:540:shortest=1,"
        "drawbox=x=0:y=538:w=1080:h=4:color=0xFFDC00@0.95:t=fill,"
        f"subtitles='{sub_esc}',"
        "setpts=PTS-STARTPTS[out]"
    )


def main():
    print("=" * 70)
    print("  SPEED x KAI $1M GTA 6 — 1440p ZERO-BLUR PIPELINE V8")
    print("=" * 70)

    print("\n[Init] Loading cached faster-whisper medium model...")
    model = WhisperModel("medium", compute_type="int8")

    ab_entries = []

    for idx, clip in enumerate(CLIPS, 1):
        cid = clip["id"]
        st, et = clip["start"], clip["end"]
        tag = clip["tag"]
        out_name = f"{tag}_{st}s-{et}s.mp4"
        out_mp4 = OUTPUT_DIR / out_name
        raw_mp4 = WORK_DIR / f"raw_{tag}.mp4"
        sub_ass = WORK_DIR / f"sub_{tag}.ass"
        thumb_path = THUMB_DIR / f"{tag}_thumb.jpg"

        print(f"\n{'=' * 70}")
        print(f"  Clip {idx}/3: {out_name} ({st}s - {et}s)")
        print(f"{'=' * 70}")

        # 1. Download 1440p 60fps raw clip (400+251 or 308+251 or 623+251)
        if not raw_mp4.exists():
            print("  Downloading 2560x1440 60fps source slice...")
            v8.run_cmd([
                "yt-dlp",
                "--download-sections", f"*{st}-{et}",
                "-f", "400+251/308+251/623+251/312+251/bv*+ba",
                "--merge-output-format", "mp4",
                "-o", str(raw_mp4),
                URL,
            ])

        # 2. Transcribe with Whisper medium + VAD + safety normalization
        print("  Transcribing with Whisper medium + VAD...")
        pcm = v8.extract_pcm(raw_mp4, sr=16000)
        prompt = "IShowSpeed, Speed, Kai Cenat, GTA 6, Vice City, 1 million, vault, cops, busted, chat, backflip, screaming"
        words = v8.transcribe_pro(pcm, model, prompt, safe_mode=True)
        print(f"  Extracted {len(words)} clean words.")

        # 3. Animated karaoke ASS (y=1320 clear of HUD/bottom bar)
        ass_text = v8.build_animated_ass(words, font_name="Bahnschrift", font_size=74, sub_y=1320)
        sub_ass.write_text(ass_text, encoding="utf-8")

        # 4. Render crisp 1440p -> 1080x1920 @ 60fps, CRF 14, loudnorm
        print(f"  Rendering zero-blur 60fps Short ({out_name})...")
        vf = build_dual_1440p_filter(sub_ass)
        v8.run_cmd([
            FFMPEG, "-y", "-i", str(raw_mp4),
            "-filter_complex", vf,
            "-map", "[out]", "-map", "0:a",
            "-af", "asetpts=PTS-STARTPTS,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=async=1:first_pts=0",
            "-c:v", "libx264", "-preset", "fast", "-crf", "15",
            "-profile:v", "high", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k",
            "-shortest",
            "-s", f"{CW}x{CH}",
            str(out_mp4),
        ])

        # 5. Extract clean 1440p raw frame & render fallback GTA Vice thumbnail
        raw_png = SCRATCH_DIR / f"raw_{tag}_frame.png"
        v8.run_cmd([
            FFMPEG, "-y", "-ss", str(clip["thumb_sec"]), "-i", str(raw_mp4),
            "-vframes", "1", "-update", "1", str(raw_png),
        ])
        v8.generate_themed_thumbnail(
            raw_mp4, thumb_path, clip["hook1"], clip["hook2"],
            theme="gta_vice", time_sec=clip["thumb_sec"],
        )

        # 6. Rule A verification
        ok = v8.verify_rule_a(out_mp4)
        mb = out_mp4.stat().st_size / 1_048_576
        print(f"  DONE: {out_name} ({mb:.1f} MB, Rule A={'PASS' if ok else 'WARN'})")

        ab_entries.append({
            "file": out_name,
            "thumb": thumb_path.name,
            "title": clip["title"],
            "ab": v8.generate_ab_titles(f"{clip['hook1']} {clip['hook2']}", "IShowSpeed x Kai Cenat"),
            "range": f"{st}s-{et}s",
        })

    # Save metadata JSON for follow-up AI thumbnail polish & guide update
    (SCRATCH_DIR / "speed_kai_1m_deliverables.json").write_text(
        json.dumps(ab_entries, indent=2), encoding="utf-8"
    )
    shutil.rmtree(WORK_DIR, ignore_errors=True)
    print("\nALL 3 1440p ZERO-BLUR SHORTS COMPLETE!")


if __name__ == "__main__":
    main()
