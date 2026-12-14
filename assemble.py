"""Edit the reel: act1 (0-12 s) crossfades into act2 (from 11 s), end card from 35 s; titles; music; -14 LUFS.
Reads bloom-processed frames from post/act1 and post/act2. Writes out/threebody_reel.mp4.
"""
import os, subprocess, sys
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.abspath(__file__))
FPS, W, H = 30, 1080, 1920
A1 = sorted(os.listdir(os.path.join(ROOT, "post", "act1")))
A2 = sorted(os.listdir(os.path.join(ROOT, "post", "act2")))
assert len(A1) == 360 and len(A2) == 720, (len(A1), len(A2))
X0 = 11.0            # act2 starts, crossfade 11-12 s
END = X0 + 24.0      # 35 s, act2 ends
TOTAL = END + 2.5
F = lambda name, size: ImageFont.truetype(os.path.join("C:/Windows/Fonts", name), size)
BOLD, LIGHT = "seguisb.ttf", "segoeuisl.ttf"

# (t_in, t_out, main, sub)
TEXTS = [
    (0.3, 4.2, "THE THREE-BODY PROBLEM", "Three masses. Newton's gravity. Nothing else."),
    (4.8, 10.6, "Figure-eight orbit", "a rare periodic solution"),
    (12.2, 17.4, "Masses 3, 4 and 5", "released from rest  ·  Burrau, 1913"),
    (18.2, 24.5, "Chaos", "a tiny change in the start, a different future"),
    (31.6, 35.0, "The lightest is flung out", "the other two leave as a pair"),
    (35.8, TOTAL, "@chri5thiano", ""),
]


def text_layer(main, sub):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    fm, fs = F(BOLD, 60 if main.isupper() else 64), F(LIGHT, 38)
    y = 300 if main != "@chri5thiano" else H // 2 - 40
    track = 6 if main.isupper() else 1
    widths = [d.textlength(c, font=fm) + track for c in main]
    x = (W - sum(widths) + track) / 2
    for c, wc in zip(main, widths):
        d.text((x, y), c, font=fm, fill=(240, 244, 255, 255)); x += wc
    if sub:
        bottom = d.textbbox((0, y), main, font=fm)[3]
        d.line([(W / 2 - 40, bottom + 22), (W / 2 + 40, bottom + 22)], fill=(255, 160, 80, 220), width=3)
        d.text(((W - d.textlength(sub, font=fs)) / 2, bottom + 40), sub, font=fs, fill=(185, 200, 230, 255))
    a = np.array(img).astype(np.float32) / 255.0
    return a[..., :3][..., ::-1].copy(), a[..., 3:4]  # BGR, alpha


LAYERS = [text_layer(m, s) for _, _, m, s in TEXTS]


def frame_bgr(path):
    return cv2.imread(path, cv2.IMREAD_COLOR).astype(np.float32) / 255.0


def env(t, t0, t1, fade=0.45):
    return float(np.clip(min((t - t0) / fade, (t1 - t) / fade), 0, 1))


music = os.path.join(ROOT, "music", "ambient_threebody.wav")
os.makedirs(os.path.join(ROOT, "out"), exist_ok=True)
out = os.path.join(ROOT, "out", "threebody_reel.mp4")
cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS),
       "-i", "-", "-i", music, "-filter_complex", "[1:a]loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[a]",
       "-map", "0:v", "-map", "[a]", "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p",
       "-profile:v", "high", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", out]
ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
n_total = int(round(TOTAL * FPS))
last = frame_bgr(os.path.join(ROOT, "post", "act2", A2[-1]))
for g in range(n_total):
    t = g / FPS
    if t < X0:
        img = frame_bgr(os.path.join(ROOT, "post", "act1", A1[g]))
    elif t < X0 + 1.0:
        a = (t - X0) / 1.0; a = a * a * (3 - 2 * a)
        img = (1 - a) * frame_bgr(os.path.join(ROOT, "post", "act1", A1[min(g, 359)])) + \
              a * frame_bgr(os.path.join(ROOT, "post", "act2", A2[g - int(X0 * FPS)]))
    elif t < END:
        img = frame_bgr(os.path.join(ROOT, "post", "act2", A2[min(g - int(X0 * FPS), 719)]))
    else:
        img = last * float(np.clip(1 - (t - END) / 1.2, 0, 1))
    for (t0, t1, _, _), (rgb, al) in zip(TEXTS, LAYERS):
        e = env(t, t0, t1)
        if e > 0:
            img = img * (1 - al * e) + rgb * al * e
    ff.stdin.write((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8).tobytes())
    if g % 150 == 0:
        print(g, "/", n_total, flush=True)
ff.stdin.close(); ff.wait()
print("written", out, "rc", ff.returncode)
