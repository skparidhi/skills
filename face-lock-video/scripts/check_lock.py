#!/usr/bin/env python3
"""Check a rendered head-lock video.

Usage: python check_lock.py OUTPUT_VIDEO WORKDIR

Writes WORKDIR/check_N.jpg: tiles spread through every shot plus the two frames either
side of every cut, each with a crosshair on that shot's lock point (from lock.json).
The head should sit on the crosshair in every tile of a locked shot.

Also prints, per locked shot, how far the picture around the lock point moves from one
frame to the next (median / 95th percentile), converted to SOURCE pixels so the numbers
mean the same at any output size. Around 1 px median is a steady lock. Isolated large
values are usually an arm crossing the face or the head turning, not a tracking fault;
a regular pattern of them is. The search window is small, so large readings are capped.
"""
import cv2, json, os, sys
import numpy as np


def main():
    src, work = sys.argv[1], sys.argv[2]
    cfg = json.load(open(os.path.join(work, "config.json")))
    lock = json.load(open(os.path.join(work, "lock.json")))
    OW, OH = lock["size"]
    shots = cfg["shots"]
    want = {}
    for si, (a, b) in enumerate(shots):
        for k in np.linspace(a, b - 1, 6).astype(int):
            want[int(k)] = si
        for k in (a, a + 1, b - 2, b - 1):
            if a <= k < b:
                want[int(k)] = si
    tw = 256 if OW >= OH else 144
    th = int(round(tw * OH / OW))
    cap = cv2.VideoCapture(src)
    tiles, i, prev, moves = [], 0, None, {}
    while True:
        ok, f = cap.read()
        if not ok:
            break
        si = next((k for k, (a, b) in enumerate(shots) if a <= i < b), None)
        info = lock["shots"][si] if si is not None else {"locked": False}
        if info.get("locked"):
            lx, ly = info["lock_xy"]
            h = int(min(OW, OH) * 0.06)
            pad = 14
            x0, y0 = int(lx) - h - pad, int(ly) - h - pad
            if x0 >= 0 and y0 >= 0 and x0 + 2 * (h + pad) <= OW and y0 + 2 * (h + pad) <= OH:
                g = cv2.cvtColor(f[y0:y0 + 2 * (h + pad), x0:x0 + 2 * (h + pad)], cv2.COLOR_BGR2GRAY)
                if prev is not None and prev[0] == si and g.std() > 3:
                    res = cv2.matchTemplate(g, prev[1][pad:-pad, pad:-pad], cv2.TM_CCOEFF_NORMED)
                    _, _, _, loc = cv2.minMaxLoc(res)
                    moves.setdefault(si, []).append(float(np.hypot(loc[0] - pad, loc[1] - pad)))
                prev = (si, g)
        if i in want:
            t = cv2.resize(f, (tw, th), interpolation=cv2.INTER_AREA)
            if info.get("locked"):
                cv2.drawMarker(t, (int(info["lock_xy"][0] * tw / OW), int(info["lock_xy"][1] * th / OH)),
                               (0, 255, 0), cv2.MARKER_CROSS, 16, 1)
            cv2.putText(t, str(i), (3, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 255, 255), 1)
            tiles.append(t)
        i += 1
    cols = 7 if OW >= OH else 11
    per = cols * (6 if OW >= OH else 4)
    for k in range(0, len(tiles), per):
        ts = tiles[k:k + per]
        rows = (len(ts) + cols - 1) // cols
        ts += [np.zeros_like(ts[0])] * (rows * cols - len(ts))
        cv2.imwrite(os.path.join(work, f"check_{k // per}.jpg"),
                    np.vstack([np.hstack(ts[r * cols:(r + 1) * cols]) for r in range(rows)]),
                    [cv2.IMWRITE_JPEG_QUALITY, 80])
    print(f"{i} frames, {OW}x{OH}, {len(tiles)} tiles")
    for si, m in sorted(moves.items()):
        m = np.array(m) / lock["shots"][si].get("scale", 1.0)
        print(f"shot {si}: frame-to-frame movement at lock point  median {np.median(m):.1f}  p95 {np.percentile(m, 95):.1f}  (source px)")


if __name__ == "__main__":
    main()
