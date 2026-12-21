"""Measure the bar grid of a recording and check picture events against it.

    python bar_grid.py MIX.wav                      # estimate bar length and first downbeat
    python bar_grid.py MIX.wav --bar 1.0525 --first 0.22 --cues cues.csv

Needs ffmpeg on PATH (it decodes any audio format). Pure standard library otherwise.
cues.csv has a header row with a `seconds` column; any other columns are echoed.

What it can and cannot tell you: it finds where the loud attacks fall and how regular
they are. It cannot tell you whether a landing FEELS on the beat; a person has to listen.
"""
import argparse, csv, math, struct, subprocess, sys

def envelope(path):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ac', '1', '-ar', '8000', '-f', 's16le', '-'],
                         capture_output=True, check=True).stdout
    data = struct.unpack('<%dh' % (len(raw)//2), raw)
    hop = 80                                              # 10 ms
    env = [math.sqrt(sum(v*v for v in data[i:i+hop])/hop) for i in range(0, len(data)-hop, hop)]
    flux = [0, 0]+[max(0, math.log1p(env[i])-math.log1p(env[i-2])) for i in range(2, len(env))]
    return env, flux

def estimate(flux, lo, hi):
    """Bar period by autocorrelation between lo and hi seconds, refined over eight bars."""
    mean = sum(flux)/len(flux); z = [v-mean for v in flux]
    def corr(lag):
        return sum(z[i]*z[i+lag] for i in range(len(z)-lag))/(len(z)-lag)
    lag = max(range(int(lo*100), int(hi*100)), key=corr)
    fine = max(range(lag*8-12, lag*8+13), key=corr)/800
    period = fine*100
    bins = [0.0]*int(round(period))
    for i, v in enumerate(flux):
        bins[int(i % period) % len(bins)] += v
    phase = max(range(len(bins)), key=lambda k: bins[k])/100
    return fine, phase

def strength(flux, t0, t1, bar, first):
    total, count, t = 0.0, 0, first
    while t < t1:
        if t >= t0:
            i = int(round(t*100)); total += max(flux[max(0, i-3):i+4] or [0]); count += 1
        t += bar
    return total/max(1, count)

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('audio')
    ap.add_argument('--bar', type=float, help='bar length in seconds (estimated if omitted)')
    ap.add_argument('--first', type=float, help='time of the first downbeat in seconds (estimated if omitted)')
    ap.add_argument('--range', type=float, nargs=2, default=(0.8, 1.3), metavar=('LO', 'HI'), help='search range for the bar length')
    ap.add_argument('--fps', type=float, default=24)
    ap.add_argument('--cues', help='CSV with a seconds column to compare with the grid')
    a = ap.parse_args()
    env, flux = envelope(a.audio)
    length = len(env)/100
    bar, first = a.bar, a.first
    if bar is None or first is None:
        est_bar, phase = estimate(flux, *a.range)
        bar = bar or est_bar
        if first is None:
            loud = max(env)*.05
            start = next(i for i, e in enumerate(env) if e > loud)/100
            first = phase
            while first > start+bar*.5: first -= bar
            while first < start-.15: first += bar
        print(f'estimated bar {bar:.4f} s, first downbeat {first:.2f} s  (check these by ear before relying on them)')
    print(f'length {length:.2f} s; bar {bar:.4f} s; first downbeat {first:.3f} s; {a.fps:g} fps')
    print('does the grid hold? best downbeat offset per 10 s section:')
    t0 = 0
    while t0 < length-4:
        t1 = min(length, t0+10)
        best = max(((strength(flux, t0, t1, bar, (first+k/100) % bar), k) for k in range(-int(bar*50), int(bar*50)+1)))
        print(f'  {t0:5.0f}-{t1:3.0f} s: {best[1]*10:+5d} ms = {best[1]/100*a.fps:+.1f} frames')
        t0 += 8
    if a.cues:
        print('events against the grid (off = frames from the nearest bar line):')
        for row in csv.DictReader(open(a.cues, encoding='utf-8')):
            t = float(row['seconds']); n = round((t-first)/bar); off = (t-(first+n*bar))*a.fps
            i = int(round(t*100)); near = max(flux[max(0, i-8):i+9] or [0]); avg = sum(flux[max(0, i-200):i+200])/400 or 1
            rest = [v for k, v in row.items() if k != 'seconds']
            label = ' '.join(' '.join(v) if isinstance(v, list) else str(v or '') for v in rest)[:60]
            flag = '' if abs(off) <= 1 else '   <-- off the bar'
            print(f'  {t:7.3f} s  bar {n:3d}  off {off:+5.1f}  onset {near/avg:4.1f}x  {label}{flag}')

if __name__ == '__main__':
    main()
