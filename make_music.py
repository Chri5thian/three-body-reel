"""Ambient bed for the three body reel (D, free time, 37.5 s).
0-11 s figure-eight: calm Dmaj9 -> Bm9, a three-note pluck motif (three bodies).
11-31.5 s chaos: Gmaj7#11 -> Em9 -> Bbmaj7 -> Asus4, plucks get denser and irregular.
31.5 s ejection: resolve to D(add9), one high bell, long tail.
"""
import json, random

DUR = 37.5
OUT = "C:/Users/chris/Videos/threebody_reel/music/"
PROG = [  # (t0, t1, pad voicing, drone)
    (0.0, 6.0, ["D3", "A3", "C#4", "E4", "F#4"], "D2"),
    (6.0, 11.4, ["B2", "F#3", "A3", "C#4", "D4"], "B1"),
    (11.0, 16.2, ["G2", "D3", "F#3", "B3", "C#4"], "G1"),
    (16.0, 21.2, ["E2", "B2", "D3", "F#3", "G3"], "E2"),
    (21.0, 26.2, ["A#1", "F3", "A3", "D4", "F4"], "A#1"),
    (26.0, 31.7, ["A2", "D3", "E3", "A3", "B3"], "A1"),
    (31.5, DUR, ["D3", "A3", "E4", "F#4", "A4"], "D2"),
]
pad, drone, pluck, bell = [], [], [], []
for t0, t1, voicing, root in PROG:
    for k, n in enumerate(voicing):
        pad.append([n, t0 + 0.06 * k, t1 - t0 + 1.2, 58 + 3 * (k % 3)])
    drone.append([root, t0, t1 - t0 + 0.8, 70])

# act 1: three-note motif, one note per second, gentle
motif = ["A4", "F#4", "E5"]
t = 0.6
while t < 10.6:
    i = int(round((t - 0.6) / 1.0))
    pluck.append([motif[i % 3], t, 0.5, 48 + (8 if i % 3 == 0 else 0)])
    t += 1.0

# act 2: irregular pentatonic plucks, density rises towards the ejection
rnd = random.Random(3)
scale = ["D4", "E4", "F#4", "A4", "B4", "D5", "E5", "F#5", "A5"]
t = 11.6
while t < 31.0:
    frac = (t - 11.6) / (31.0 - 11.6)
    pluck.append([rnd.choice(scale), round(t, 3), 0.35, int(40 + 22 * frac + rnd.randint(-4, 4))])
    t += rnd.uniform(0.75, 1.35) * (1.0 - 0.62 * frac)

bell = [["A5", 31.55, 2.5, 70], ["D6", 31.62, 4.0, 62], ["F#5", 33.6, 3.0, 46]]

vverb = lambda mix, dec: {"mix": mix, "decay": dec, "predelay": 40.0, "colormode": "eighties",
                          "reverbmode": "Hall1984", "highcut": 6500.0, "lowcut": 110.0}
rc20 = {"magnitude": 40.0, "noise_amount": 3.0, "wobble_amount": 30.0, "distort_amount": 6.0,
        "digital_amount": 0.0, "space_amount": 0.0, "loss_amount": 6.0, "echo_amount": 0.0}
spec = {
    "sample_rate": 48000, "duration": DUR, "out": OUT + "ambient_threebody.wav",
    "fade_in": 2.0, "fade_out": 4.5, "peak_db": -1.0,
    "tracks": [
        {"name": "pad (Memory V)", "instrument": "Memory V", "gain_db": -4,
         "params": {"osc1_ramp_on_off": True, "osc2_ramp_on_off": True, "osc3_triangle_on_off": True, "osc3_level": 4.0,
                    "osc1_level": 7.0, "osc2_level": 7.0, "cutoff_hz": 1700.0, "emphasis": 6.0, "contour_amount": 18.0,
                    "filter_env_attack_s": 2.5, "filter_env_decay_s": 4.0, "filter_env_sustain": 60.0, "filter_env_release_s": 4.0,
                    "amp_env_attack_s": 2.2, "amp_env_decay_s": 5.0, "amp_env_sustain": 90.0, "amp_env_release_s": 4.0,
                    "velocity_amount": 2.0, "volume_db": -6.0},
         "notes": pad,
         "effects": [{"plugin": "RC-20 Retro Color v2", "params": rc20},
                     {"plugin": "ValhallaVintageVerb", "params": vverb(42.0, 8.0)},
                     {"builtin": "LadderFilter", "mode": "LPF24", "cutoff_hz": 4200},
                     {"builtin": "HighpassFilter", "cutoff_frequency_hz": 140}]},
        {"name": "drone (Mini V)", "instrument": "Mini V4", "gain_db": -14,
         "params": {"osc_1_range": "16'", "osc_2_range": "8'", "osc_1_waveform": "Triangle", "osc_2_waveform": "Triangle",
                    "osc_2_fine_semitones": 0.06, "osc_3_volume": 0.0, "osc_1_volume": 9.0, "osc_2_volume": 4.0,
                    "filter_cutoff_hz": 380.0, "filter_emphasis": 1.0, "filter_contour_amount": 0.0,
                    "vca_attack_s": 2.5, "vca_decay_s": 4.0, "vca_sustain": 9.0},
         "notes": drone,
         "effects": [{"builtin": "LowpassFilter", "cutoff_frequency_hz": 900},
                     {"plugin": "ValhallaVintageVerb", "params": vverb(20.0, 5.0)}]},
        {"name": "plucks (Mini V)", "instrument": "Mini V4", "gain_db": -5,
         "params": {"osc_1_range": "8'", "osc_2_range": "4'", "osc_1_waveform": "Triangle", "osc_2_waveform": "Triangle",
                    "osc_2_fine_semitones": -0.05, "osc_3_volume": 0.0, "osc_2_volume": 3.0,
                    "filter_cutoff_hz": 3600.0, "filter_emphasis": 1.5, "filter_contour_amount": 2.0,
                    "vcf_decay_s": 0.25, "vcf_sustain": 1.5, "vca_attack_s": 0.002, "vca_decay_s": 0.6, "vca_sustain": 0.0},
         "notes": pluck + bell,
         "effects": [{"builtin": "Delay", "delay_seconds": 0.42, "feedback": 0.38, "mix": 0.25},
                     {"plugin": "ValhallaVintageVerb", "params": vverb(45.0, 6.0)},
                     {"builtin": "HighpassFilter", "cutoff_frequency_hz": 220}]},
    ],
    "master": [{"plugin": "Ozone 12 Maximizer", "params": {}}],
}
import os
os.makedirs(OUT, exist_ok=True)
json.dump(spec, open(OUT + "spec.json", "w"), indent=1)
print(len(pad), "pad", len(drone), "drone", len(pluck), "pluck notes")
