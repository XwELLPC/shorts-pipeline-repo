import sys
from pathlib import Path

SCRATCH = Path(r"C:\Users\premc\.gemini\antigravity\brain\009f6489-8ee6-4695-973f-0deb4f4ec8a3\scratch")
sys.path.insert(0, str(SCRATCH))
import viral_shorts_pipeline_v9 as v9

ev = v9.parse_vtt_events(SCRATCH / "kai_finale.en.vtt")

ZONES = [
    ("Z1_plane_crash_750", 740, 815),
    ("Z2_alarm_sleep_3020", 3010, 3085),
    ("Z3_mic_fire_3320", 3235, 3380),
    ("Z4_cops_rookie_5150", 5150, 5225),
    ("Z5_bathroom_7360", 7360, 7430),
    ("Z6_raul_burn_10170", 10170, 10240),
    ("Z7_beat_judge_11090", 11085, 11155),
    ("Z8_locked_up_11675", 11670, 11740),
    ("Z9_kill_me_12290", 12280, 12360),
    ("Z10_bday_text_14450", 14450, 14530),
    ("Z11_aura_14905", 14900, 14975),
    ("Z12_hand_shake_15780", 15780, 15855),
    ("Z13_repo_19280", 19280, 19355),
    ("Z14_chat_mad_20320", 20320, 20400),
    ("Z15_m7_22710", 22705, 22780),
    ("Z16_plot_armor_24040", 24040, 24115),
    ("Z17_finale_death_25050", 25040, 25145),
    ("Z18_worst_ending_cal_25350", 25350, 25465),
    ("Z19_free_roam_cal_25525", 25525, 25600),
    ("Z20_rate_gta6_25810", 25810, 26120),
    ("Z21_five_endings_speed_26560", 26560, 26725),
]

for label, s, e in ZONES:
    print(f"\n=== {label} ({s}s - {e}s) ===")
    for ts, te, txt in ev:
        if s <= ts <= e:
            print(f"  {ts:7.1f}-{te:7.1f}: {txt}")
