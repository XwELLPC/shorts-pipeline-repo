# Viral Shorts Pipeline (V8–V11)

Zero-cost, 100% copyright-safe YouTube Shorts extraction, context-driven 9:16 editing, kinetic subtitle, and non-AI creator thumbnail pipeline.

## Highlights

- **Zero Paid APIs / Zero AI Slop:** Runs completely locally using `yt-dlp`, `ffmpeg`, `faster-whisper`, OpenCV, Pillow, NumPy, and optional local `u2net_human_seg.onnx` segmentation.
- **Copyright Safety Gate:** Cross-checks `.en.vtt` `[music]` cues and 12-semitone chromagram spectral checks (`music_idx`) so clipped segments stay free of background music copyright flags.
- **Context-Aware V10/V11 Editing (`viral_shorts_pipeline_v9.py`):**
  - Context profiles (`showcase`, `action`, `reaction`) with persistent small top-corner reaction PIP (`gameplay_pip`) or crisp Lanczos + AMD FidelityFX CAS facecam splits (`<=1.5x` upscale).
  - Semantic neon italic karaoke ASS subtitles with profanity safe-masking and adaptive Y positioning.
  - Persistent small in-video context titles (`render_small_persistent_title_png`), procedural stereo transition SFX (`whoosh`, `boom`, `impact`, `riser`, tension pulse), and EBU R128 loudness normalization.
- **Real-Frame Creator Thumbnails:** Non-AI studio-graded 4K frame compositors (`_build_v8_clean_thumbs.py`, `_build_v7_modern_thumbs.py`, `_build_v5_pro_thumbs.py`).

## Repository Layout

- `viral_shorts_pipeline_v9.py` — Core V9–V11 engine (copyright audit, hook scanner, ASS builder, procedural SFX, context-aware assembler, thumbnail helpers).
- `viral_shorts_pipeline_v8.py` — Prior V8 core engine for 1080p/1440p renderers.
- `render_kai_finale_v11_14_15.py` — V11 targeted renderer for Shorts 14 & 15 (constant live facecam + CAS sharpness + small title + V10/V11 subtitles).
- `render_kai_finale_v10.py` — V10 full Finale renderer (Shorts 13–15).
- `render_kai_finale_v5.py` — V9 Finale 4K->1080p60 renderer.
- `render_speed_kai_million_v8.py` — IShowSpeed x Kai Cenat $1,000,000 Challenge 1440p V8 renderer (`speed_kai_1m_deliverables.json`).
- `_build_v8_clean_thumbs.py`, `_build_v7_modern_thumbs.py`, `_build_v5_pro_thumbs.py`, `_grab_4k_thumb_frames.py` — 4K frame extractors and thumbnail compositors.
- `download_and_transcribe_v5.py`, `scan_clean_finale.py`, `analyze_kai_finale.py` — VOD hook search, copyright safety scanning, and Whisper word-timing extraction.
- `Titles_and_Thumbnails/` — Final YouTube Shorts upload titles, descriptions, hashtags (`TITLES_AND_UPLOAD_GUIDE.md`, `titles.txt`), and 15 `.jpg` thumbnails (`v1`–`v5`).
- `legacy/` — Earlier V3–V7 prototypes, helper inspection scripts, and audit utilities preserved for reference.

## Prerequisites

- Python 3.10+ (`opencv-python`, `pillow`, `numpy`, `faster-whisper`, and optional `onnxruntime` for U2Net cutouts)
- `ffmpeg` and `ffprobe` on `PATH` (or installed via WinGet `Gyan.FFmpeg`)
- `yt-dlp` on `PATH`
- Windows fonts used by default templates (`ariblk.ttf`, `bahnschrift.ttf`, `impact.ttf`, `FRAHV.TTF`, `seguibl.ttf`)

> **Note:** Large media binaries (`.mp4`, `.wav`, `.m4a`, `.webm`), subtitles caches (`.vtt`, `.ass`), and `u2net_human_seg.onnx` weights (~176 MB) are intentionally excluded via `.gitignore`.
