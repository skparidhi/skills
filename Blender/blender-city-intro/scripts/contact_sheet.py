"""Tile rendered frames into one labelled sheet, for review before any video is rendered.

    python contact_sheet.py FRAMES_DIR OUT.png [--cols 4] [--fps 24] [--width 640]

Frames are PNG or JPG files whose names are frame numbers (0001.png, 0037.png ...).
Each tile is labelled with its time in seconds. Needs Pillow.

Do the labels here, not with ffmpeg's drawtext: on Windows drawtext can crash when it
cannot find a font configuration.
"""
import argparse
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

def font(size):
    for name in ('arialbd.ttf', 'DejaVuSans-Bold.ttf', 'Arial Bold.ttf'):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default()

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('frames'); ap.add_argument('out')
    ap.add_argument('--cols', type=int, default=4); ap.add_argument('--fps', type=float, default=24)
    ap.add_argument('--width', type=int, default=640, help='tile width in pixels')
    a = ap.parse_args()
    files = sorted(p for p in Path(a.frames).iterdir() if p.suffix.lower() in ('.png', '.jpg', '.jpeg') and p.stem.isdigit())
    if not files:
        raise SystemExit('No numbered frames found in '+a.frames)
    first = Image.open(files[0]); w = a.width; h = round(first.height*w/first.width)
    rows = (len(files)+a.cols-1)//a.cols
    sheet = Image.new('RGB', (w*a.cols, h*rows), (10, 12, 18))
    f = font(max(12, w//32))
    for i, path in enumerate(files):
        tile = Image.open(path).convert('RGB').resize((w, h))
        label = f'{(int(path.stem)-1)/a.fps:.2f} s  (frame {int(path.stem)})'
        d = ImageDraw.Draw(tile); tw = d.textlength(label, font=f)
        d.rectangle((0, h-f.size-10, tw+16, h), fill=(0, 0, 0)); d.text((8, h-f.size-6), label, fill=(255, 230, 170), font=f)
        sheet.paste(tile, ((i % a.cols)*w, (i//a.cols)*h))
    sheet.save(a.out)
    print(a.out, f'{len(files)} frames, {sheet.width}x{sheet.height}')

if __name__ == '__main__':
    main()
