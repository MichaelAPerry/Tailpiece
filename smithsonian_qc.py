"""Inspect saved IBM cells offline. Flags trigger review, never deletion."""
import argparse
import csv
import gzip
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from smithsonian import ROOT

SHADES = str.maketrans(" ░▒▓█", "\x00\x01\x02\x03\x04")


def cells(art):
    lines = art.splitlines()
    if not lines or any(len(line) != 480 for line in lines) or set(art) - set(" ░▒▓█\n"):
        raise ValueError("invalid grid")
    return np.frombuffer(''.join(lines).translate(SHADES).encode('ascii'),
                         dtype=np.uint8).reshape(-1, 480)


def analyze(grid):
    flags = []
    ink = grid > 0
    rows, cols = np.where(ink)
    if not len(rows):
        return ['blank'], 0, (0, 0, 0, 0)
    y, bottom = int(rows.min()), int(rows.max()) + 1
    x, right = int(cols.min()), int(cols.max()) + 1
    crop = grid[y:bottom, x:right]
    h, w = crop.shape
    density = crop.mean() / 4
    if density < .035:
        flags.append('sparse')
    if density > .66:
        flags.append('dark')
    if w < 220 or h < 48:
        flags.append('small')
    if 2 * h > w:
        flags.append('portrait')
    if w * h < grid.size * .62:
        flags.append('wide margins')
    if min(h, w) < 10:
        return flags, 0, (x, y, right, bottom)
    for line in (crop.mean(0), crop.mean(1)):
        mid = line[len(line)//5:-len(line)//5]
        if len(mid) >= 5 and np.convolve(mid, np.ones(5)/5, 'valid').min() < .012:
            flags.append('possible panels')
            break
    # Test whether light and dark areas remain distinct at letter size.
    small = np.asarray(Image.fromarray(crop * 60).resize((80, 48), Image.Resampling.BOX))
    contrast = small.std() / 240
    if contrast < .095:
        flags.append('flat')
    score = contrast * min(1, w / (3*h)) * min(1, density/.17) * min(1, .45/density)
    return flags, round(float(score), 4), (x, y, right, bottom)


def read(path):
    with gzip.open(path, 'rt', encoding='utf8') as stream:
        return json.load(stream)


def scan():
    seen = {}
    result = []
    for path in sorted((ROOT / 'art').glob('*.json.gz')):
        d = read(path)
        art = d['ascii']
        grid = cells(art)
        flags, score, box = analyze(grid)
        if d['license'] != 'CC0' or not d['objectURL']:
            flags.append('check provenance')
        digest = hashlib.sha256(art.encode()).hexdigest()
        if digest in seen and 'blank' not in flags:
            flags.append('duplicate of ' + seen[digest])
        seen[digest] = d['mediaID']
        result.append(dict(file=path.name, media=d['mediaID'], source=d['source'],
                           title=d['title'], url=d['objectURL'], rows=len(grid),
                           bytes=path.stat().st_size, original_bytes=d['sourceBytes'],
                           flags='; '.join(flags), score=score, box=' '.join(map(str, box))))
    result.sort(key=lambda r: (bool(r['flags']), -r['score'], r['media']))
    with (ROOT / 'qc.csv').open('w', encoding='utf8', newline='') as out:
        writer = csv.DictWriter(out, fieldnames=result[0])
        writer.writeheader()
        writer.writerows(result)
    print(len(result), 'records;', sum(not r['flags'] for r in result), 'without flags')


def sheet(start, count, output, across=5, width=240, height=144):
    with (ROOT / 'qc.csv').open(encoding='utf8') as f:
        rows = list(csv.DictReader(f))[start:start+count]
    page = Image.new('L', (across*width, ((len(rows)+across-1)//across)*height), 238)
    draw = ImageDraw.Draw(page)
    for i, row in enumerate(rows):
        grid = cells(read(ROOT/'art'/row['file'])['ascii'])
        preview = Image.fromarray((255 - grid.astype(float)*63.75).astype('uint8'))
        scale = min((width-6)/480, (height-18)/(2*len(grid)))
        preview = preview.resize((round(480*scale), round(2*len(grid)*scale)), Image.Resampling.LANCZOS)
        x, y = i % across * width, i // across * height
        page.paste(preview, (x+(width-preview.width)//2, y+2))
        draw.text((x+6, y+height-15), str(i+start), fill=0)
    page.save(output)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sheet', type=int)
    parser.add_argument('--output', type=Path, default=ROOT/'review.png')
    args = parser.parse_args()
    if args.sheet is None:
        scan()
    else:
        sheet(args.sheet, 40, args.output)
