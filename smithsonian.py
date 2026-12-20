"""Build a local 480-column collection from Smithsonian Open Access on S3."""
import argparse
import tailpiece
import subprocess
import hashlib
from concurrent.futures import ThreadPoolExecutor
import gzip
import json
from pathlib import Path
import re
import threading
import time
import http.client
import socket
from urllib.error import URLError
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import urlopen, Request

ROOT = Path('collection/smithsonian')
BUCKET = 'https://smithsonian-open-access.s3.amazonaws.com/'
UNITS = ('saam', 'fsg', 'chndm', 'nmah')
lock = threading.Lock()
stop = threading.Event()
last = 0


def get(key):
    global last
    with lock:
        time.sleep(max(0, last + 0.25 - time.monotonic()))
        if stop.is_set() or (ROOT / "HALTED").exists():
            raise RuntimeError('Batch halted')
        last = time.monotonic()
        with (ROOT / 'requests.log').open('a') as log:
            print(time.time(), key, file=log)
    try:
        with urlopen(Request(BUCKET + quote(key), headers={'User-Agent': 'Tailpiece/1.0 (offline CC0 print collection)'}), timeout=90) as r:
            return r.read()
    except HTTPError as exc:
        if exc.code in (403, 429, 503):
            stop.set()
            (ROOT / "HALTED").write_text(str(exc), encoding="utf8")
        raise


def candidate(data):
    c = data['content']
    d = c.get('descriptiveNonRepeating', {})
    media = next((m for m in d.get('online_media', {}).get('media', [])
                  if m.get('type') == 'Images' and m.get('usage', {}).get('access') == 'CC0'
                  and m.get('content') and m.get('idsId')), None)
    if not media:
        return
    index = c.get('indexedStructured', {})
    free = c.get('freetext', {})
    title = d.get('title', {}).get('content', '')
    tags = index.get('topic', [])
    desc = [p.get('content', '') for p in free.get('physicalDescription', [])]
    m = str([index.get('object_type', []), desc]).lower()
    s = str([title, tags]).lower()
    if re.search('photograph|mezzotint|negative|postage stamp|textile|fabric|furniture|ceramic|silver|cotton|porcelain|wallpaper', m):
        return
    if not re.search(r"woodcut|wood[ -]?block|etching|engraving|lithograph|drawing|pen and ink|pen and black ink|linocut|print[s']", m):
        return
    if not re.search(SUBJECT, s) or re.search('portrait|battle|nude|crucifi', s):
        return
    return dict(objectID=d['record_ID'], title=title, tags=tags, medium=desc,
                artistDisplayName=[n['content'] for n in free.get('name', []) if n.get('content')],
                objectURL=d.get('record_link') or d.get('guid'), source=d.get('data_source'),
                license='CC0', mediaID=media['idsId'])


def shard(key):
    path = ROOT / 'catalog' / (key.replace('/', '-') + '.json')
    if path.exists():
        return
    records = []
    lines = get('metadata/edan/' + key + '.txt').splitlines()
    for line in lines:
        record = candidate(json.loads(line))
        if record:
            records.append(record)
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(dict(scanned=len(lines), records=records)), encoding='utf8')
    tmp.replace(path)


def catalog():
    (ROOT / 'catalog').mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(shard, (f'{u}/{i:02x}' for u in UNITS for i in range(256))))

SUBJECT = r'\b(landscapes?|seascapes?|cityscapes?|mountains?|rivers?|lakes?|ports?|boats?|ships?|harbou?rs?|snow|winter|trees?|woods?|forests?|villages?|towns?|streets?|cottages?|bridges?|birds?|animals?|gardens?|flowers?|plants?|farms?|horses?|dogs?|cats?|railroads?|sailing|coast|shore|christmas|moonlight|sunsets?|architecture|nature|botanical)\b'


def candidates():
    seen = set()
    for path in sorted((ROOT / 'catalog').glob('*.json')):
        for record in json.loads(path.read_text(encoding='utf8'))['records']:
            mid = record['mediaID']
            if mid not in seen:
                seen.add(mid)
                yield record


def media_key(mid):
    unit = mid.split('-')[0].lower()
    if unit not in ('saam', 'fs', 'nmah', 'chsdm', 'sia') or '/' in mid:
        raise ValueError(mid)
    return f'media/{unit}/{mid}.jpg'


def save(record):
    mid = record['mediaID']
    name = hashlib.sha256(mid.encode()).hexdigest()[:24]
    path = ROOT / 'art' / (name + '.json.gz')
    if path.exists():
        return
    try:
        if record.get('license') != 'CC0':
            raise ValueError('Missing CC0 image rights')
        key = media_key(mid)
        jpeg = get(key)
        art = tailpiece.convert(jpeg)
    except HTTPError as exc:
        if exc.code not in (404, 500, 502, 504):
            stop.set()
            raise
        issue = str(exc.code)
    except (URLError, socket.timeout, http.client.IncompleteRead) as exc:
        issue = "interrupted " + str(exc)
    except (ValueError, subprocess.SubprocessError) as exc:
        issue = str(exc)
    else:
        tmp = path.with_suffix('.part')
        with gzip.open(tmp, 'wt', encoding='utf8') as stream:
            json.dump(dict(record, ascii=art, imageKey=key, sourceBytes=len(jpeg)), stream, ensure_ascii=False)
        tmp.replace(path)
        return
    with lock, (ROOT / 'unavailable.tsv').open('a') as f:
        print(mid, issue, sep='\t', file=f)


def images(limit=None, unit=None):
    (ROOT / 'art').mkdir(parents=True, exist_ok=True)
    records = [r for r in candidates() if not unit or r["mediaID"].startswith(unit + "-")]
    if not records:
        raise ValueError("No candidates. Check the catalog and unit code.")
    with ThreadPoolExecutor(8) as pool:
        list(pool.map(save, records[:limit]))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', choices=('catalog', 'images'))
    parser.add_argument('--limit', type=int)
    parser.add_argument("--unit")
    args = parser.parse_args()
    if args.stage == 'catalog':
        catalog()
    else:
        images(args.limit, args.unit)


def scene_art(record, bounds):
    """Return the selected grid cells without modifying the archived record."""
    left, top, right, bottom = (int(bounds[k]) for k in ('left', 'top', 'right', 'bottom'))
    rows = record['ascii'].splitlines()
    if (record['mediaID'] != bounds['media'] or not 0 <= top < bottom <= len(rows)
            or not 0 <= left < right <= 480):
        raise ValueError('Selection does not match artwork')
    return '\n'.join(line[left:right] for line in rows[top:bottom])
