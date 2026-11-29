import re, os, sys
import bisect

FUNNY_TRIGGERS = [
    r'\b(hahaha|hahaha|lmao|crying|laughing|tears)\b',
    r'\b(what the hell|what the fuck|what the frick|what is that|what did he say)\b',
    r'\b(no way|no shot|you gotta be kidding|are you serious|ain\'t no way)\b',
    r'\b(oh my god|omg|jesus|bro look|look at this)\b',
    r'\b(bark|woof|ishowspeed|ronaldo|suiii)\b',
    r'\b(run run|he dead|i\'m dead|he shot me|he killed me|cops cops|wasted|busted)\b',
    r'\b(shut up|shut your bitch ass|get out|get off)\b',
    r'\b(chat|fanum|ray|duke|agent|druski)\b',
    r'\b(stop stop|don\'t shoot|chill chill|relax relax)\b',
]
TRIG_REGEX = re.compile('|'.join(FUNNY_TRIGGERS), re.IGNORECASE)

def parse_vtt(fp):
    events = []
    time_re = re.compile(r'(\d{2}):(\d{2}):(\d{2})\.(\d{3})\s*-->\s*(\d{2}):(\d{2}):(\d{2})\.(\d{3})')
    tag_re = re.compile(r'<[^>]+>')
    with open(fp, 'r', encoding='utf-8', errors='ignore') as f:
        content = f.read()
    
    blocks = content.split('\n\n')
    for b in blocks:
        lines = b.strip().splitlines()
        for idx, line in enumerate(lines):
            m = time_re.search(line)
            if m:
                s_h, s_m, s_s, s_ms = map(int, m.groups()[:4])
                e_h, e_m, e_s, e_ms = map(int, m.groups()[4:])
                st = s_h * 3600 + s_m * 60 + s_s + s_ms / 1000.0
                et = e_h * 3600 + e_m * 60 + e_s + e_ms / 1000.0
                txt = ' '.join(tag_re.sub('', l).strip() for l in lines[idx+1:])
                if txt and not txt.startswith('NOTE'):
                    events.append((st, et, txt))
                break
    return events

for tag, fn in [('qSyo5d', 'qSyo5d.en.vtt'), ('hwSg39', 'hwSg39.en.vtt'), ('H4PyJl', 'H4PyJl.en.vtt')]:
    fp = 'C:/Users/premc/Videos/Shorts/inspect/' + fn
    events = parse_vtt(fp)
    print(f'\n=== {tag}: {len(events)} events ===', flush=True)
    if not events: continue
    
    starts = [e[0] for e in events]
    scored_events = []
    for st, et, txt in events:
        m = len(TRIG_REGEX.findall(txt))
        w = len(txt.split())
        scored_events.append((m * 15 + w * 0.1, txt))
    
    # Sliding window of 55s using bisect
    duration = 55
    window_scores = []
    max_time = int(events[-1][1])
    step = 10
    
    for t in range(60, min(max_time - duration - 60, 50000), step):
        t_end = t + duration
        i_left = bisect.bisect_left(starts, t)
        i_right = bisect.bisect_right(starts, t_end)
        if i_right - i_left < 4: continue
        total_score = sum(scored_events[i][0] for i in range(i_left, i_right))
        window_scores.append((total_score, t, t_end, i_left, i_right))
    
    window_scores.sort(key=lambda x: x[0], reverse=True)
    chosen = []
    for sc, s, e, il, ir in window_scores:
        if any(abs(s - cs) < 1800 for _, cs, _, _, _ in chosen): continue
        chosen.append((sc, s, e, il, ir))
        if len(chosen) >= 3: break
    
    for rank, (sc, s, e, il, ir) in enumerate(chosen, 1):
        h, m = divmod(s, 3600); m, sec = divmod(m, 60)
        sample = ' '.join(events[i][2] for i in range(il, min(il + 4, ir)))
        print(f'  Clip {rank}: [{h:02d}:{m:02d}:{sec:02d}] ({s}s-{e}s) Score={sc:.1f}', flush=True)
        print(f'     "{sample[:140]}..."', flush=True)
