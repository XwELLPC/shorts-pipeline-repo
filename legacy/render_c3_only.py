"""
Render ONLY Clip 3 (7222s-7278s) — YOU'RE CHEATING?!
Raw already downloaded to work_v8_million/raw_v4_speed_kai_1m_c3.mp4
"""
import sys, re, shutil
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import viral_shorts_pipeline_v8 as v8
from faster_whisper import WhisperModel

FFMPEG  = v8.FFMPEG
FFPROBE = v8.FFPROBE
CW, CH  = 1080, 1920

OUTPUT_DIR  = Path(r"C:\Users\premc\Videos\Shorts")
THUMB_DIR   = OUTPUT_DIR / "Titles_and_Thumbnails"
WORK_DIR    = OUTPUT_DIR / "work_v8_million"
SCRATCH_DIR = Path(__file__).parent

for d in [OUTPUT_DIR, THUMB_DIR, WORK_DIR]:
    d.mkdir(parents=True, exist_ok=True)

CLIP = {
    "id": "c3",
    "start": 7222,
    "end": 7278,
    "tag": "v4_speed_kai_1m_c3",
    "title": "KAI ACCUSES SPEED OF CHEATING IN $1M GTA 6 RACE! 🤬💸 #shorts #gta6 #ishowspeed #kaicenat",
    "hook1": "YOU'RE",
    "hook2": "CHEATING?!",
    "thumb_sec": 22,
}

def build_dual_1440p_filter(sub_ass: Path) -> str:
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

def apply_whisper_fixes(ass_text: str) -> str:
    """Fix common Whisper hallucinations for this content."""
    fixes = [
        (r"\bCHET\b", "CHAT"),
        (r"\bBRE\b", "BRO"),
        (r"\bCHECK\b", "CHAT"),
        (r"\bSTARTS\b", "RESTART"),
        (r"\bRESTARTS\b", "RESTART"),
        (r"\bAGREED ON NOW\b", "AGREED ON IT"),
        (r"\bI'M GONNA\b", "IF I DIE"),
        (r"\bRE-?START S\b", "RESTART"),
    ]
    for pat, rep in fixes:
        ass_text = re.sub(pat, rep, ass_text, flags=re.IGNORECASE)
    return ass_text

def main():
    clip = CLIP
    st, et  = clip["start"], clip["end"]
    tag     = clip["tag"]
    out_name = f"{tag}_{st}s-{et}s.mp4"
    out_mp4  = OUTPUT_DIR / out_name
    raw_mp4  = WORK_DIR / f"raw_{tag}.mp4"
    sub_ass  = WORK_DIR / f"sub_{tag}.ass"
    sub_fixed = WORK_DIR / f"sub_{tag}_fixed.ass"

    print("=" * 70)
    print("  CLIP 3 ONLY: YOU'RE CHEATING?! — 7222s-7278s")
    print("=" * 70)

    if not raw_mp4.exists():
        print("  ERROR: raw_mp4 not found! Run yt-dlp first.")
        sys.exit(1)

    sz = raw_mp4.stat().st_size / 1_048_576
    print(f"  Raw file: {sz:.1f} MB ✓")

    # 2. Transcribe
    print("\n  Loading Whisper medium model...")
    model = WhisperModel("medium", compute_type="int8")
    print("  Transcribing with Whisper medium + VAD...")
    pcm = v8.extract_pcm(raw_mp4, sr=16000)
    prompt = (
        "IShowSpeed, Kai Cenat, GTA 6, cheating, bro, we agreed, money, "
        "die, restart, run, chat, start, race, one million"
    )
    words = v8.transcribe_pro(pcm, model, prompt, safe_mode=True)
    print(f"  Extracted {len(words)} clean words.")
    for w in words[:20]:
        try:
            print(f"    [{w['start']:.2f}s] {w['word']}")
        except (TypeError, KeyError):
            print(f"    {w}")

    # 3. Build ASS subtitles
    ass_text = v8.build_animated_ass(
        words, font_name="Bahnschrift", font_size=74, sub_y=1320
    )
    sub_ass.write_text(ass_text, encoding="utf-8")
    print(f"  ASS written: {sub_ass}")

    # Apply post-processing fixes
    fixed = apply_whisper_fixes(sub_ass.read_text(encoding="utf-8"))
    sub_fixed.write_text(fixed, encoding="utf-8")
    print(f"  Fixed ASS written: {sub_fixed}")

    # 4. Render
    print(f"\n  Rendering {out_name}...")
    vf = build_dual_1440p_filter(sub_fixed)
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

    # 5. Rule A verification
    ok = v8.verify_rule_a(out_mp4)
    mb = out_mp4.stat().st_size / 1_048_576
    print(f"\n  DONE: {out_name}")
    print(f"  Size: {mb:.1f} MB")
    print(f"  Rule A: {'PASS ✓' if ok else 'WARN ✗'}")

    # 6. Extract thumbnail frame
    raw_png = SCRATCH_DIR / f"raw_{tag}_frame.png"
    v8.run_cmd([
        FFMPEG, "-y", "-ss", str(clip["thumb_sec"]), "-i", str(raw_mp4),
        "-vframes", "1", "-update", "1", str(raw_png),
    ])
    print(f"  Thumbnail frame saved: {raw_png}")

    print("\n  Clip 3 render COMPLETE!")

if __name__ == "__main__":
    main()
