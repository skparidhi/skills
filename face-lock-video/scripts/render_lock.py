#!/usr/bin/env python3
"""Render the head-locked video from WORKDIR/track.npy.

Usage:
  python render_lock.py VIDEO WORKDIR OUTPUT [--aspect source|9:16|W:H] [--height PX]
         [--anchor natural|center] [--watermark PNG] [--wm-margin X:Y]
         [--sharpen AMOUNT] [--crf N] [--preset NAME]

How the framing works: every shot gets a virtual camera, a crop window of the output
aspect that moves with the head so the head lands on one fixed output pixel for the
whole shot. The window is shrunk (zoomed in) by exactly as much as the head travels in
that shot, so it never leaves the source frame: no borders, no blur fill, and no more
zoom than the lock needs. The lock point is chosen per shot; it is not forced to the
centre unless --anchor center is given (the default for a changed aspect, horizontally).

Shots listed in config "nolock" get a static window of the same aspect. Optional config
"pan": {"<shot index>": [x_start, x_end]} slides that window's centre across the shot.

Audio is copied untouched from VIDEO. A watermark PNG is composited after the transform,
so it stays fixed on screen. Writes WORKDIR/lock.json with each shot's zoom and lock point.
"""
import argparse, json, os, subprocess
import cv2
import numpy as np


def smooth(a, sig=1.0):
    r = 4
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sig) ** 2)
    k /= k.sum()
    return np.convolve(np.pad(a, (r, r), "edge"), k, "valid")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src"); ap.add_argument("work"); ap.add_argument("dst")
    ap.add_argument("--aspect", default="source")
    ap.add_argument("--height", type=int)
    ap.add_argument("--anchor", choices=["natural", "center"])
    ap.add_argument("--watermark")
    ap.add_argument("--wm-margin", default="24:20")
    ap.add_argument("--sharpen", type=float, default=0.0)
    ap.add_argument("--crf", type=int, default=18)
    ap.add_argument("--preset", default="slow")
    a = ap.parse_args()

    cfg = json.load(open(os.path.join(a.work, "config.json")))
    T = np.load(os.path.join(a.work, "track.npy"))
    cap = cv2.VideoCapture(a.src)
    W, H = int(cap.get(3)), int(cap.get(4))
    fps = cap.get(cv2.CAP_PROP_FPS)
    N = cfg["shots"][-1][1]

    if a.aspect == "source":
        ar = W / H
    else:
        aw, ah = a.aspect.split(":")
        ar = float(aw) / float(ah)
    OH = a.height or (H if a.aspect == "source" else (1920 if ar < 1 else H))
    OW = int(round(OH * ar / 2)) * 2
    OH = OH // 2 * 2
    anchor = a.anchor or ("natural" if a.aspect == "source" else "center")
    bw = min(W, H * ar)            # largest window of the output aspect inside the source
    bh = bw / ar

    # Many clips contain repeated frames (25 fps footage in a 30 fps file). The picture
    # does not move on a repeat, so the transform must not move either, and smoothing has
    # to run over unique frames only; otherwise the lock shimmers at ~5 Hz.
    pv, dd = None, []
    while True:
        ok, f = cap.read()
        if not ok:
            break
        g = cv2.resize(f, (160, 90)).astype(np.int16)
        dd.append(0.0 if pv is None else float(np.abs(g - pv).mean()))
        pv = g
    dd = np.array(dd[:N])
    lm = np.array([np.median(dd[max(0, i - 8):i + 9]) for i in range(len(dd))])
    dup = (dd < 0.3 * lm) & (lm > 0.2)
    dup[0] = False

    X, Y = T[:, 0].copy(), T[:, 1].copy()
    S, TX, TY = np.zeros(N), np.zeros(N), np.zeros(N)
    report = []
    for si, (s0, s1) in enumerate(cfg["shots"]):
        if si in cfg.get("nolock", []):
            s = OW / bw
            pan = cfg.get("pan", {}).get(str(si))
            cx = np.linspace(pan[0], pan[1], s1 - s0) if pan else np.full(s1 - s0, W / 2)
            cx = np.clip(cx, bw / 2, W - bw / 2)
            S[s0:s1], TX[s0:s1], TY[s0:s1] = s, OW / 2 - s * cx, OH / 2 - s * (H / 2)
            report.append({"shot": si, "locked": False})
            continue
        u = [k for k in range(s0, s1) if not dup[k]]
        X[u], Y[u] = smooth(X[u]), smooth(Y[u])
        for k in range(s0 + 1, s1):
            if dup[k]:
                X[k], Y[k] = X[k - 1], Y[k - 1]
        x, y = X[s0:s1], Y[s0:s1]
        rx, ry = x.max() - x.min(), y.max() - y.min()
        z = max(1.0, bw / (W - rx), bh / (H - ry)) * 1.012 + 0.004
        ww, wh = bw / z, bh / z
        lox, hix = ww - (W - x.max()), x.min()      # feasible head offset inside the window
        loy, hiy = wh - (H - y.max()), y.min()
        ox = float(np.clip(ww / 2, lox, hix)) if anchor == "center" else 0.5 * (lox + hix)
        oy = 0.5 * (loy + hiy)
        s = OW / ww
        S[s0:s1], TX[s0:s1], TY[s0:s1] = s, s * (ox - x), s * (oy - y)
        report.append({"shot": si, "locked": True, "zoom": round(z, 3), "scale": round(s, 4), "lock_xy": [round(s * ox, 1), round(s * oy, 1)]})
        print(f"shot {si}: zoom {z:.3f}, head locked at ({s * ox:.0f},{s * oy:.0f}) of {OW}x{OH}")
    json.dump({"size": [OW, OH], "shots": report}, open(os.path.join(a.work, "lock.json"), "w"), indent=1)

    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{OW}x{OH}",
           "-r", f"{fps:.6f}", "-i", "-", "-i", a.src]
    pre = f"unsharp=5:5:{a.sharpen}:5:5:0.0" if a.sharpen > 0 else "null"
    if a.watermark:
        mx, my = a.wm_margin.split(":")
        cmd += ["-i", a.watermark, "-filter_complex", f"[0:v]{pre}[v];[v][2:v]overlay=W-w-{mx}:H-h-{my}[o]", "-map", "[o]"]
    else:
        cmd += ["-vf", pre, "-map", "0:v"]
    cmd += ["-map", "1:a?", "-c:v", "libx264", "-crf", str(a.crf), "-preset", a.preset, "-pix_fmt", "yuv420p",
            "-c:a", "copy", "-movflags", "+faststart", a.dst]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    cap = cv2.VideoCapture(a.src)
    interp = cv2.INTER_LANCZOS4 if OW / bw > 1.5 else cv2.INTER_CUBIC
    for i in range(N):
        ok, f = cap.read()
        if not ok:
            break
        s = S[i]
        x0, y0, x1, y1 = -TX[i] / s, -TY[i] / s, (OW - TX[i]) / s, (OH - TY[i]) / s
        assert x0 >= -0.01 and y0 >= -0.01 and x1 <= W + 0.01 and y1 <= H + 0.01, (i, x0, y0, x1, y1)
        M = np.float32([[s, 0, TX[i]], [0, s, TY[i]]])
        p.stdin.write(cv2.warpAffine(f, M, (OW, OH), flags=interp, borderMode=cv2.BORDER_REPLICATE).tobytes())
    p.stdin.close()
    p.wait()
    print("frames", i + 1 if ok else i, "ffmpeg rc", p.returncode)


if __name__ == "__main__":
    main()
