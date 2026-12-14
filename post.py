"""Post pass for the reel frames: bloom (multi-scale glow of the highlights) and a soft vignette.
Usage: python post.py <in_dir_or_png> <out_dir> [threshold]
"""
import os, sys, glob
import numpy as np
import cv2

THR = float(sys.argv[3]) if len(sys.argv) > 3 else 0.42
_vig = None


def bloom(img):
    global _vig
    x = img.astype(np.float32) / 255.0
    lum = x.max(axis=2, keepdims=True)
    hi = x * np.clip((lum - THR) / (1 - THR), 0, 1)
    # same glow as sigmas 4, 14, 40, 90 at half resolution, but the wide ones computed at 1/8 resolution
    hw, hh = x.shape[1] // 2, x.shape[0] // 2
    small = cv2.resize(hi, (hw, hh), interpolation=cv2.INTER_AREA)
    tiny = cv2.resize(small, (hw // 4, hh // 4), interpolation=cv2.INTER_AREA)
    glow = 0.55 * cv2.GaussianBlur(small, (0, 0), 4) + 0.45 * cv2.GaussianBlur(small, (0, 0), 14)
    wide = 0.35 * cv2.GaussianBlur(tiny, (0, 0), 10) + 0.25 * cv2.GaussianBlur(tiny, (0, 0), 22.5)
    glow += cv2.resize(wide, (hw, hh), interpolation=cv2.INTER_LINEAR)
    glow = cv2.resize(glow, (x.shape[1], x.shape[0]), interpolation=cv2.INTER_LINEAR)
    y = 1 - (1 - x) * (1 - np.clip(glow, 0, 1))  # screen blend
    if _vig is None or _vig.shape[:2] != x.shape[:2]:
        h, w = x.shape[:2]
        yy, xx = np.mgrid[0:h, 0:w]
        r = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2)
        _vig = (1 - 0.38 * np.clip(r - 0.45, 0, 1) ** 1.6)[..., None].astype(np.float32)
    y *= _vig
    return (np.clip(y, 0, 1) * 255 + 0.5).astype(np.uint8)


if __name__ == "__main__":
    src, dst = sys.argv[1], sys.argv[2]
    os.makedirs(dst, exist_ok=True)
    files = [src] if src.lower().endswith(".png") else sorted(f for f in glob.glob(os.path.join(src, "*.png")) if not os.path.basename(f).startswith("sheet"))
    for k, f in enumerate(files):
        out = os.path.join(dst, os.path.basename(f))
        if os.path.exists(out) and os.path.getmtime(out) > os.path.getmtime(f):
            continue
        cv2.imwrite(out, bloom(cv2.imread(f, cv2.IMREAD_COLOR)))
        if k % 60 == 0:
            print(k, "/", len(files), flush=True)
    print("post done", len(files))
