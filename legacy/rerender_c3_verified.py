"""
Rebuild 100% audio-verified synced ASS subtitles for Clip 3 (7222s-7278s)
and re-render v4_speed_kai_1m_c3_7222s-7278s.mp4 cleanly.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import viral_shorts_pipeline_v8 as v8

FFMPEG = v8.FFMPEG
CW, CH = 1080, 1920
OUTPUT_DIR = Path(r"C:\Users\premc\Videos\Shorts")
WORK_DIR = OUTPUT_DIR / "work_v8_million"

RAW_MP4 = WORK_DIR / "raw_v4_speed_kai_1m_c3.mp4"
SUB_ASS = WORK_DIR / "sub_v4_speed_kai_1m_c3_fixed.ass"
OUT_MP4 = OUTPUT_DIR / "v4_speed_kai_1m_c3_7222s-7278s.mp4"

# Word-level timings verified against c3_audio.mp3 + Whisper unfiltered + VTT
WORDS = [
    # 0.00 - 3.25 (Kai)
    (0.00, 0.55, "HE'S"),
    (0.55, 1.12, "SELLING!"),
    (1.15, 1.32, "IF"),
    (1.32, 1.48, "I"),
    (1.48, 1.85, "DIE,"),
    (1.85, 2.05, "THE"),
    (2.05, 2.42, "MONEY"),
    (2.42, 2.78, "DOESN'T"),
    (2.78, 3.25, "RESTART!"),
    # 3.32 - 9.15 (Speed)
    (3.32, 3.80, "YES"),
    (3.80, 4.28, "IT"),
    (4.28, 5.12, "DOES!"),
    (5.15, 5.65, "BRO,"),
    (5.65, 6.15, "WE"),
    (6.15, 6.65, "ALREADY"),
    (6.65, 7.15, "AGREED"),
    (7.15, 7.40, "ON"),
    (7.40, 7.68, "THAT!"),
    (7.75, 7.95, "NO,"),
    (7.95, 8.12, "ON"),
    (8.12, 8.26, "MY"),
    (8.26, 8.42, "LIFE"),
    (8.42, 8.58, "WE"),
    (8.58, 8.76, "AGREED"),
    (8.76, 8.90, "ON"),
    (8.90, 9.15, "THAT!"),
    # 9.20 - 14.12 (Kai)
    (9.20, 9.50, "NO"),
    (9.50, 9.80, "IT'S"),
    (9.80, 10.20, "NOT,"),
    (10.20, 10.60, "NO"),
    (10.60, 11.00, "IT"),
    (11.00, 11.60, "DOESN'T!"),
    (11.75, 12.05, "IT'S"),
    (12.05, 12.25, "IN"),
    (12.25, 12.45, "MY"),
    (12.45, 12.80, "BANK"),
    (12.80, 13.20, "ACCOUNT,"),
    (13.20, 13.45, "BRO!"),
    (13.45, 13.65, "WHAT"),
    (13.65, 13.80, "ARE"),
    (13.80, 13.92, "YOU"),
    (13.92, 14.02, "TALKING"),
    (14.02, 14.12, "ABOUT?!"),
    # 14.12 - 17.98 (Speed)
    (14.12, 14.60, "DOESN'T"),
    (14.60, 14.86, "MATTER,"),
    (14.86, 15.06, "BRO!"),
    (15.06, 15.28, "YOUR"),
    (15.28, 15.50, "WHOLE"),
    (15.50, 15.76, "RUN"),
    (15.76, 16.24, "RESTARTS,"),
    (16.38, 16.68, "BRO!"),
    (16.68, 17.12, "YOU"),
    (17.12, 17.24, "ALREADY"),
    (17.24, 17.66, "KNOW,"),
    (17.66, 17.98, "BRO!"),
    # 18.06 - 20.12 (Kai)
    (18.06, 18.28, "YOU'RE"),
    (18.28, 19.16, "CHEATING!"),
    (19.16, 19.64, "YOU'RE"),
    (19.64, 19.88, "CHEATING,"),
    (19.88, 20.12, "BRO!"),
    # 21.16 - 24.36 (Speed)
    (21.16, 21.54, "NO"),
    (21.54, 21.98, "CUZ"),
    (22.04, 22.18, "BRO,"),
    (22.20, 22.50, "WE"),
    (22.50, 22.74, "AGREED"),
    (22.74, 23.10, "ON"),
    (23.10, 23.26, "IT!"),
    (23.26, 23.48, "WE"),
    (23.48, 23.72, "AGREED"),
    (23.72, 23.88, "ON"),
    (23.88, 24.36, "IT!"),
    # 25.02 - 30.75 (Kai)
    (25.02, 25.50, "HE'S"),
    (25.50, 25.68, "CHEATING!"),
    (25.68, 26.08, "HE'S"),
    (26.08, 26.20, "CHEATING!"),
    (26.20, 26.35, "ON"),
    (26.35, 26.58, "GOD"),
    (26.64, 26.80, "HE'S"),
    (26.80, 27.15, "CHEATING!"),
    (27.30, 27.70, "NOT"),
    (27.70, 28.10, "MY"),
    (28.10, 28.60, "ACTUAL"),
    (28.60, 29.30, "TOTAL!"),
    (29.50, 30.10, "THAT'S"),
    (30.10, 30.75, "DUMB!"),
    # 30.80 - 40.42 (Speed)
    (30.80, 31.24, "BRO,"),
    (31.50, 31.68, "NO,"),
    (31.68, 32.10, "IT"),
    (32.10, 32.54, "RESTARTS,"),
    (32.54, 32.80, "BRO!"),
    (32.82, 32.98, "YOU"),
    (32.98, 33.12, "DON'T"),
    (33.12, 33.24, "HAVE"),
    (33.24, 33.40, "TO"),
    (33.40, 33.52, "GIVE"),
    (33.52, 33.66, "AWAY"),
    (33.66, 33.82, "THE"),
    (33.82, 34.18, "MONEY,"),
    (34.18, 34.52, "BUT"),
    (34.52, 34.72, "YOUR"),
    (34.72, 34.98, "BAR"),
    (34.98, 35.70, "RESTARTS!"),
    (35.70, 36.04, "THE"),
    (36.04, 36.28, "BAR"),
    (36.28, 36.54, "ON"),
    (36.54, 36.72, "THE"),
    (36.72, 36.96, "THING"),
    (36.96, 37.66, "RESTARTS!"),
    (38.14, 38.58, "YES,"),
    (38.58, 39.00, "IT"),
    (39.00, 39.24, "DOES,"),
    (39.40, 39.46, "BRO,"),
    (39.46, 39.68, "WE"),
    (39.68, 39.94, "AGREED"),
    (39.94, 40.20, "ON"),
    (40.20, 40.42, "THAT!"),
    # 40.50 - 42.25 (Kai)
    (40.50, 41.10, "HOW"),
    (41.10, 41.45, "WAS"),
    (41.45, 41.80, "THAT"),
    (41.80, 42.25, "FAIR?!"),
    # 42.34 - 45.96 (Speed)
    (42.34, 42.78, "BRO,"),
    (42.78, 43.22, "WE"),
    (43.22, 43.50, "BRO,"),
    (43.50, 43.88, "WE"),
    (43.88, 44.14, "AGREED"),
    (44.14, 44.36, "ON"),
    (44.36, 44.48, "THAT"),
    (44.48, 44.64, "FROM"),
    (44.64, 44.92, "THE"),
    (44.92, 45.10, "START!"),
    (45.12, 45.26, "WHAT"),
    (45.26, 45.36, "ARE"),
    (45.36, 45.54, "YOU"),
    (45.54, 45.74, "TALKING"),
    (45.74, 45.96, "ABOUT?!"),
    # 46.80 - 52.35 (Kai)
    (46.80, 47.20, "NO,"),
    (47.20, 47.50, "I"),
    (47.50, 48.00, "SAID"),
    (48.00, 48.45, "IF"),
    (48.45, 48.75, "YOU"),
    (48.75, 49.05, "HAVE"),
    (49.05, 49.30, "THE"),
    (49.30, 49.85, "BAGS"),
    (49.85, 50.20, "ON"),
    (50.20, 50.65, "YOU,"),
    (50.65, 51.10, "IT'S"),
    (51.10, 51.60, "NOT"),
    (51.60, 52.35, "IT!"),
    # 52.58 - 55.60 (Speed)
    (52.58, 53.02, "BRO,"),
    (53.02, 53.24, "YOU"),
    (53.24, 53.38, "DID"),
    (53.38, 53.56, "NOT"),
    (53.56, 53.76, "SAY"),
    (53.76, 53.94, "THAT,"),
    (53.94, 54.18, "BRO!"),
    (54.32, 54.56, "NO,"),
    (54.60, 54.82, "BRO!"),
    (54.92, 55.20, "NO"),
    (55.20, 55.54, "IT..."),
]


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


def main():
    ass_text = v8.build_animated_ass(
        WORDS, font_name="Bahnschrift", font_size=74, sub_y=1320
    )
    SUB_ASS.write_text(ass_text, encoding="utf-8")
    print(f"Wrote {len(WORDS)} verified words to {SUB_ASS}")

    vf = build_dual_1440p_filter(SUB_ASS)
    v8.run_cmd([
        FFMPEG, "-y", "-i", str(RAW_MP4),
        "-filter_complex", vf,
        "-map", "[out]", "-map", "0:a",
        "-af", "asetpts=PTS-STARTPTS,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=async=1:first_pts=0",
        "-c:v", "libx264", "-preset", "fast", "-crf", "15",
        "-profile:v", "high", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k",
        "-shortest",
        "-s", f"{CW}x{CH}",
        str(OUT_MP4),
    ])

    ok = v8.verify_rule_a(OUT_MP4)
    mb = OUT_MP4.stat().st_size / 1_048_576
    print(f"DONE: {OUT_MP4.name} ({mb:.1f} MB, Rule A={'PASS' if ok else 'WARN'})")


if __name__ == "__main__":
    main()
