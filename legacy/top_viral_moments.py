import bisect
from find_funny_moments_fast import parse_vtt, TRIG_REGEX

for tag, fn in [('qSyo5d', 'qSyo5d.en.vtt'), ('hwSg39', 'hwSg39.en.vtt'), ('H4PyJl', 'H4PyJl.en.vtt')]:
    fp = 'C:/Users/premc/Videos/Shorts/inspect/' + fn
    events = parse_vtt(fp)
    starts = [e[0] for e in events]
    scored = []
    for st, et, txt in events:
        m = len(TRIG_REGEX.findall(txt))
        w = len(txt.split())
        scored.append((m * 20 + w * 0.1, txt))
    
    duration = 55
    window_scores = []
    max_time = int(events[-1][1])
    for t in range(60, min(max_time - duration - 60, 80000), 10):
        t_end = t + duration
        il = bisect.bisect_left(starts, t)
        ir = bisect.bisect_right(starts, t_end)
        if ir - il < 5: continue
        sc = sum(scored[i][0] for i in range(il, ir))
        window_scores.append((sc, t, t_end, il, ir))
    
    window_scores.sort(key=lambda x: x[0], reverse=True)
    chosen = []
    for sc, s, e, il, ir in window_scores:
        if any(abs(s - cs) < 1800 for _, cs, _, _, _ in chosen): continue
        chosen.append((sc, s, e, il, ir))
        if len(chosen) >= 6: break
    
    print(f'=== {tag} Top Moments ===')
    for rank, (sc, s, e, il, ir) in enumerate(chosen, 1):
        h, m = divmod(s, 3600); m, sec = divmod(m, 60)
        lines = [events[i][2] for i in range(il, ir)]
        dedup = []
        for l in lines:
            if not dedup or l != dedup[-1]:
                dedup.append(l)
        txt = ' '.join(dedup)
        print(f'  #{rank} [{h:02d}:{m:02d}:{sec:02d}] ({s}s-{e}s) Score={sc:.1f}')
        print(f'     "{txt[:240]}..."\n')
