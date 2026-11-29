import re, os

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
        lines = f.readlines()
    
    cur_start, cur_end, cur_text = None, None, []
    for line in lines:
        m = time_re.search(line)
        if m:
            if cur_start is not None and cur_text:
                full_t = ' '.join(cur_text).strip()
                if full_t:
                    events.append((cur_start, cur_end, full_t))
            s_h, s_m, s_s, s_ms = map(int, m.groups()[:4])
            e_h, e_m, e_s, e_ms = map(int, m.groups()[4:])
            cur_start = s_h * 3600 + s_m * 60 + s_s + s_ms / 1000.0
            cur_end = e_h * 3600 + e_m * 60 + e_s + e_ms / 1000.0
            cur_text = []
        elif cur_start is not None:
            clean = tag_re.sub('', line).strip()
            if clean and not clean.startswith('NOTE') and not '-->' in clean:
                cur_text.append(clean)
    if cur_start is not None and cur_text:
        events.append((cur_start, cur_end, ' '.join(cur_text).strip()))
    return events

for tag, fn in [('qSyo5d', 'qSyo5d.en.vtt'), ('hwSg39', 'hwSg39.en.vtt'), ('H4PyJl', 'H4PyJl.en.vtt')]:
    fp = 'C:/Users/premc/Videos/Shorts/inspect/' + fn
    events = parse_vtt(fp)
    print(f'=== {tag}: loaded {len(events)} subtitle events ===')
    if not events: continue
    max_time = int(events[-1][1])
    
    window_scores = []
    step = 5
    duration = 55
    for start in range(60, min(max_time - duration - 60, 40000), step):
        end = start + duration
        sub_slice = [t for s, e, t in events if (s >= start and s <= end) or (e >= start and e <= end)]
        txt = ' '.join(sub_slice)
        if len(txt) < 80: continue
        matches = len(TRIG_REGEX.findall(txt))
        words = len(txt.split())
        score = matches * 12 + words * 0.1
        window_scores.append((score, start, end, txt[:160]))
    
    window_scores.sort(key=lambda x: x[0], reverse=True)
    chosen = []
    for sc, s, e, sample in window_scores:
        if any(abs(s - cs) < 1200 for _, cs, _, _ in chosen): continue
        chosen.append((sc, s, e, sample))
        if len(chosen) >= 4: break
    
    for i, (sc, s, e, sample) in enumerate(chosen, 1):
        h, m = divmod(s, 3600); m, sec = divmod(m, 60)
        print(f'  #{i} [{h:02d}:{m:02d}:{sec:02d}] ({s}s-{e}s) Score={sc:.1f}')
        print(f'     "{sample}..."')
