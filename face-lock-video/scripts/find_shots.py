#!/usr/bin/env python3
"""Find hard cuts and export review images for picking the subject's head.

Usage: python find_shots.py VIDEO WORKDIR

Writes into WORKDIR:
  config.json      {"shots": [[start, end), ...], "nolock": [], "kf": {}}  (edit this)
  sheet_N.jpg      contact sheets, one tile every 15 frames, labelled with frame numbers
  first_N.jpg      first frame of every shot with a coordinate grid in SOURCE pixels
"""
import cv2, json, os, sys
import numpy as np


def main():
    src, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    cap = cv2.VideoCapture(src)
    W, H = int(cap.get(3)), int(cap.get(4))
    small, thumbs = [], []
    while True:
        ok, f = cap.read()
        if not ok:
            break
        small.append(cv2.resize(f, (160, 90)).astype(np.int16))
        thumbs.append(cv2.resize(f, (320, 180)))
    n = len(small)
    d = np.array([0.0] + [float(np.abs(small[i] - small[i - 1]).mean()) for i in range(1, n)])
    bright = np.array([float(s.mean()) for s in small])
    # A cut is a large jump that also stands out from the local motion level. Fades are
    # gradual, so they do not trigger; repeated frames give d ~ 0 and are ignored.
    cuts = [0]
    for i in range(1, n):
        local = np.median(d[max(0, i - 12):i + 13])
        if d[i] > 30 and d[i] > 3 * max(local, 1.0) and i - cuts[-1] > 4 and bright[i] > 12:
            cuts.append(i)
    cuts.append(n)
    shots = [[cuts[i], cuts[i + 1]] for i in range(len(cuts) - 1)]
    cfg_path = os.path.join(out, "config.json")
    if not os.path.exists(cfg_path):
        json.dump({"shots": shots, "nolock": [], "kf": {}}, open(cfg_path, "w"), indent=1)
    print(f"{n} frames, {W}x{H}, {len(shots)} shots: {shots}")
    print("cut strengths:", [(c, round(d[c], 1)) for c in cuts[1:-1]])

    tiles = []
    for i in range(0, n, 15):
        t = thumbs[i].copy()
        cv2.putText(t, str(i), (4, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
        tiles.append(t)
    per = 30
    for p in range(0, len(tiles), per):
        ts = tiles[p:p + per] + [np.zeros_like(tiles[0])] * (per - len(tiles[p:p + per]))
        cv2.imwrite(os.path.join(out, f"sheet_{p // per}.jpg"),
                    np.vstack([np.hstack(ts[r * 6:(r + 1) * 6]) for r in range(5)]),
                    [cv2.IMWRITE_JPEG_QUALITY, 80])

    cap = cv2.VideoCapture(src)
    want = {a for a, _ in shots}
    grids, i = [], 0
    stepx = max(80, int(round(W / 8 / 40)) * 40)
    stepy = max(60, int(round(H / 6 / 40)) * 40)
    while True:
        ok, f = cap.read()
        if not ok:
            break
        if i in want:
            s = 640 / W
            t = cv2.resize(f, (640, int(H * s)))
            for x in range(0, W, stepx):
                cv2.line(t, (int(x * s), 0), (int(x * s), t.shape[0]), (0, 255, 255), 1)
                cv2.putText(t, str(x), (int(x * s) + 2, t.shape[0] - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 255, 255), 1)
            for y in range(0, H, stepy):
                cv2.line(t, (0, int(y * s)), (640, int(y * s)), (0, 255, 255), 1)
                cv2.putText(t, str(y), (2, int(y * s) + 12), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 255, 255), 1)
            cv2.putText(t, f"f{i}", (540, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
            grids.append(t)
        i += 1
    for k in range(0, len(grids), 4):
        ts = grids[k:k + 4] + [np.zeros_like(grids[0])] * (4 - len(grids[k:k + 4]))
        cv2.imwrite(os.path.join(out, f"first_{k // 4}.jpg"),
                    np.vstack([np.hstack(ts[:2]), np.hstack(ts[2:])]), [cv2.IMWRITE_JPEG_QUALITY, 85])


if __name__ == "__main__":
    main()
