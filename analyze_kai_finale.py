import re
import sys
from pathlib import Path

SCRATCH = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRATCH))
import viral_shorts_pipeline_v9 as v9

vtt = SCRATCH / "kai_finale.en.vtt"
events = v9.parse_vtt_events(vtt)
print(f"Total VTT events: {len(events)}, duration covered: {events[0][0]:.1f}s -> {events[-1][1]:.1f}s")

# 1. Standard v9 hook finder across the whole 7.6h stream
hooks = v9.find_viral_hooks(vtt, top_k=20, min_spacing_sec=600, target_duration=52, scan_step_sec=2)
print("\n=== TOP 20 V9 HOOKS ACROSS ENTIRE 7.6h STREAM ===")
for i, h in enumerate(hooks, 1):
    print(f"{i:2d}. score={h['score']:6.1f} | {h['start']:7.1f}s - {h['end']:7.1f}s | {h['sample']}")

# 2. Specific Finale / Ending / GTA 6 beating / intense reaction search
finale_re = re.compile(
    r"\b(beat|beating|finale|ending|credits|final mission|no way|oh my god|bro|"
    r"jason|lucia|killed|dead|shoot|die|crying|tears|mission passed|we did it|chat)\b",
    re.IGNORECASE,
)

# Check especially last 90 minutes (22000s to end)
late_windows = []
starts = [e[0] for e in events]
import bisect
for t in range(21500, int(events[-1][1]) - 55, 5):
    il = bisect.bisect_left(starts, t)
    ir = bisect.bisect_right(starts, t + 52)
    if ir - il < 6:
        continue
    win = events[il:ir]
    txt = " ".join(e[2] for e in win)
    hits = len(v9.HYPE_REGEX.findall(txt)) + len(finale_re.findall(txt))
    wps = len(txt.split()) / 52.0
    score = hits * 10 + wps * 8
    late_windows.append((score, t, t + 52, txt[:220]))

late_windows.sort(reverse=True)
print("\n=== TOP 12 LATE STREAM / FINALE WINDOWS (21500s+) ===")
seen = []
for sc, s, e, txt in late_windows:
    if any(abs(s - x) < 180 for x in seen):
        continue
    seen.append(s)
    print(f"{len(seen):2d}. score={sc:6.1f} | {s}s - {e}s | {txt}")
    if len(seen) >= 12:
        break
