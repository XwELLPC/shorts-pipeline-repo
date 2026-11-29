from find_funny_moments_fast import parse_vtt
import re

def show_clip_details(vtt_file, start, end, label):
    events = parse_vtt('C:/Users/premc/Videos/Shorts/inspect/' + vtt_file)
    clip_lines = []
    for s, e, t in events:
        if (s >= start and s <= end) or (e >= start and e <= end):
            clip_lines.append(t)
    
    # Deduplicate rolling lines
    dedup = []
    for l in clip_lines:
        if not dedup or l != dedup[-1]:
            dedup.append(l)
    
    full_text = ' '.join(dedup)
    h, m = divmod(start, 3600); m, sec = divmod(m, 60)
    print(f"\n=======================================================")
    print(f"[{label}] {start}s - {end}s ({h:02d}h {m:02d}m {sec:02d}s)")
    print(f"=======================================================")
    print(full_text[:400])

print("--- VIDEO 1: qSyo5d (Speed) ---")
show_clip_details('qSyo5d.en.vtt', 320, 375, "V1-C1: Kickoff Freakout")
show_clip_details('qSyo5d.en.vtt', 36400, 36455, "V1-C2: Speed Getting Arrested")
show_clip_details('qSyo5d.en.vtt', 5610, 5665, "V1-C3: Speed & Lucia Anxiety Heist")

print("\n--- VIDEO 2: hwSg39 (Speed) ---")
show_clip_details('hwSg39.en.vtt', 44100, 44155, "V2-C1: Hilarious Chicken Heist")
show_clip_details('hwSg39.en.vtt', 24370, 24425, "V2-C2: Football in GTA 6 / Crying")
show_clip_details('hwSg39.en.vtt', 61350, 61405, "V2-C3: Intense Cop Attack / Screaming")

print("\n--- VIDEO 3: H4PyJl (Kai Cenat) ---")
show_clip_details('H4PyJl.en.vtt', 23530, 23585, "V3-C1: Kai Going Crazy with Chat")
show_clip_details('H4PyJl.en.vtt', 7810, 7865, "V3-C2: Kai Cops Pursuit Freakout")
show_clip_details('H4PyJl.en.vtt', 2930, 2985, "V3-C3: Vice City Hitchhiker Encounter")
