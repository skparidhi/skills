#!/usr/bin/env python3
"""Track the subject's head through each shot from hand-placed keyframes.

Usage: python track_head.py VIDEO WORKDIR [SHOT_INDEXES e.g. 0,4,7]

Reads WORKDIR/config.json:
  shots   [[start, end), ...]
  nolock  [shot indexes with no usable head]            (left untracked)
  kf      {"frame": [x, y, head_size_px], ...}          head centre in SOURCE pixels
  hold_from  optional frame number; the position is frozen from there (fades to black)

Each shot needs at least one keyframe. Between two keyframes the tracker runs forward
from the first and backward from the second, and the two passes are cross-faded, so a
keyframe is an exact correction at that frame.

Writes WORKDIR/track.npy (N x 3: x, y, head size; NaN where untracked) and
WORKDIR/overlay_<shot>.jpg, a dense sheet of crops centred on the tracked point.
"""
import cv2, json, os, sys
import numpy as np


def run(frames, order, init):
    x, y, s = init
    up = 2.0 if s < 60 else 1.0          # CSRT is weak on tiny targets, so upscale small heads
    box = s * 1.5 * up

    def prep(f):
        return cv2.resize(f, None, fx=up, fy=up, interpolation=cv2.INTER_CUBIC) if up != 1 else f

    tr = cv2.TrackerCSRT_create()
    tr.init(prep(frames[order[0]]), (int(x * up - box / 2), int(y * up - box / 2), int(box), int(box)))
    res, last = {order[0]: (x, y)}, (x, y)
    for i in order[1:]:
        ok, b = tr.update(prep(frames[i]))
        if ok:
            last = ((b[0] + b[2] / 2) / up, (b[1] + b[3] / 2) / up)
        res[i] = last
    return res


def main():
    src, out = sys.argv[1], sys.argv[2]
    only = [int(v) for v in sys.argv[3].split(",")] if len(sys.argv) > 3 else None
    cfg = json.load(open(os.path.join(out, "config.json")))
    kf = {int(k): v for k, v in cfg["kf"].items()}
    cap = cv2.VideoCapture(src)
    n = cfg["shots"][-1][1]
    tpath = os.path.join(out, "track.npy")
    T = np.load(tpath) if os.path.exists(tpath) else np.full((n, 3), np.nan)
    fi = 0
    for si, (a, b) in enumerate(cfg["shots"]):
        frames = []
        while fi < b:
            ok, f = cap.read()
            if not ok:
                raise SystemExit(f"video ended at frame {fi}, config says {b}")
            if fi >= a:
                frames.append(f)
            fi += 1
        if si in cfg.get("nolock", []) or (only is not None and si not in only):
            continue
        ks = sorted(k for k in kf if a <= k < b)
        if not ks:
            raise SystemExit(f"shot {si} [{a},{b}) has no keyframe; add one or list it in nolock")
        m = b - a
        P, size = np.zeros((m, 2)), np.zeros(m)
        for j, k in enumerate(ks):
            nxt = ks[j + 1] if j + 1 < len(ks) else None
            fw = run(frames, list(range(k - a, (nxt if nxt is not None else b - 1) - a + 1)), kf[k])
            if nxt is not None:
                bw = run(frames, list(range(nxt - a, k - a - 1, -1)), kf[nxt])
                for i in range(k - a, nxt - a + 1):
                    w = (i - (k - a)) / max(1, nxt - k)
                    P[i] = (1 - w) * np.array(fw[i]) + w * np.array(bw[i])
                    size[i] = (1 - w) * kf[k][2] + w * kf[nxt][2]
            else:
                for i in range(k - a, m):
                    P[i], size[i] = fw[i], kf[k][2]
            if j == 0 and k > a:
                bw = run(frames, list(range(k - a, -1, -1)), kf[k])
                for i in range(0, k - a):
                    P[i], size[i] = bw[i], kf[k][2]
        T[a:b, :2], T[a:b, 2] = P, size
        tiles = []
        for i in range(0, m, 6):
            r = int(size[i] * 2.2)
            cx, cy = P[i]
            c = cv2.warpAffine(frames[i], np.float32([[1, 0, r - cx], [0, 1, r - cy]]), (2 * r, 2 * r), borderValue=(60, 0, 60))
            c = cv2.resize(c, (132, 132))
            cv2.drawMarker(c, (66, 66), (0, 255, 0), cv2.MARKER_CROSS, 14, 1)
            cv2.putText(c, str(a + i), (3, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 255, 255), 1)
            tiles.append(c)
        cols = 11
        rows = (len(tiles) + cols - 1) // cols
        tiles += [np.zeros_like(tiles[0])] * (rows * cols - len(tiles))
        cv2.imwrite(os.path.join(out, f"overlay_{si}.jpg"),
                    np.vstack([np.hstack(tiles[r * cols:(r + 1) * cols]) for r in range(rows)]),
                    [cv2.IMWRITE_JPEG_QUALITY, 82])
        print(f"shot {si} [{a},{b}) tracked", flush=True)
    hold = cfg.get("hold_from")
    if hold is not None and 0 < hold < n and not np.isnan(T[hold - 1, 0]):
        for si, (a, b) in enumerate(cfg["shots"]):
            if a <= hold < b:
                T[hold:b] = T[hold - 1]
    np.save(tpath, T)


if __name__ == "__main__":
    main()
