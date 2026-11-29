import bisect
import re
import sys
from pathlib import Path
import cv2
import numpy as np

SCRATCH = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRATCH))
import viral_shorts_pipeline_v9 as v9

# 1. Measure exact webcam box in layout_3600.png (3840x2160)
img = cv2.imread(str(SCRATCH / "layout_3600.png"))
h, w, _ = img.shape
print(f"Sample resolution: {w}x{h}")
# Check horizontal strip at x=300 to find exact y1, y2 of webcam
col = img[:, 300, :].astype(int)
# Compare purple/room strip brightness/color variance vs dark night sky in 3600
diffs = np.abs(np.diff(col, axis=0)).sum(axis=1)
# Print around y=800..1350 where gradients spike
spikes_y = [y for y in range(800, 1360) if diffs[y] > 40]
print("Webcam Y-edge candidates (at x=300):", spikes_y[:10], "...", spikes_y[-10:] if len(spikes_y) > 10 else "")
# Check vertical strip at y=1050 to find x_right of webcam
row = img[1050, :, :].astype(int)
rdiffs = np.abs(np.diff(row, axis=0)).sum(axis=1)
spikes_x = [x for x in range(700, 850) if rdiffs[x] > 40]
print("Webcam X-right candidates (at y=1050):", spikes_x)

# 2. Parse clean VTT events (with fixed parse_vtt_events)
vtt = SCRATCH / "kai_finale.en.vtt"
events = v9.parse_vtt_events(vtt)
print(f"\nClean VTT events: {len(events)}, duration: {events[0][0]:.1f}s -> {events[-1][1]:.1f}s")

# Check first 15 events to confirm dedup is spotless
print("Sample first 8 events:")
for e in events[:8]:
    print(f"  [{e[0]:6.1f}s - {e[1]:6.1f}s] {e[2]}")

# 3. Search all top hooks cleanly
hooks = v9.find_viral_hooks(vtt, top_k=25, min_spacing_sec=480, target_duration=52, scan_step_sec=2)
print("\n=== TOP 25 CLEAN HOOKS ACROSS STREAM ===")
for i, hk in enumerate(hooks, 1):
    print(f"{i:2d}. score={hk['score']:6.1f} | {hk['start']:7.1f}s - {hk['end']:7.1f}s | {hk['sample']}")

# 4. Inspect timeline of finale climax (24500s -> 26900s) in ~60s buckets
print("\n=== FINALE CLIMAX TIMELINE (24500s - 26900s) ===")
starts = [e[0] for e in events]
for t in range(24500, 26900, 60):
    il = bisect.bisect_left(starts, t)
    ir = bisect.bisect_right(starts, t + 60)
    txt = " ".join(e[2] for e in events[il:ir])
    if txt.strip():
        print(f"[{t:5d}s-{t+60:5d}s] {txt[:220]}")
