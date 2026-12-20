"""Collect a small selection of Met prints for offline use."""
import argparse
import gzip
from concurrent.futures import ThreadPoolExecutor
from threading import Lock
import json
from pathlib import Path
import re
import subprocess
import time
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import urlopen

BASE = "https://collectionapi.metmuseum.org/public/collection/"


_gate = Lock()
_next_start = 0.0


def fetch(url):
    global _next_start
    with _gate:
        delay = _next_start - time.monotonic()
        if delay > 0:
            time.sleep(delay)
        _next_start = time.monotonic() + 1 / 40
    with urlopen(url, timeout=30) as response:
        return response.read()


def eligible(work):
    return (work.get("isPublicDomain") is True
            and work.get("department") == "Drawings and Prints"
            and (work.get("primaryImageSmall") or "").startswith("https://images.metmuseum.org/")
            and bool(re.search("etching|engraving|woodcut", work.get("medium") or "", re.I)))


# The converter counts UTF-8 bytes, so use single-byte levels first.
LEVELS = "0123456789ABCDEFGHIJKLMNOPQRSTUV"
BLOCKS = str.maketrans(LEVELS, " " * 12 + "░" * 4 + "▒" * 4 + "▓" * 3 + "█" * 9)


def convert(jpeg, ibm=True, width=480):
    if not jpeg.startswith(b"\xff\xd8"):
        raise ValueError("Expected a JPEG from the Met")
    command = ["ascii-image-converter", "-", "-W", str(width), "-n"]
    if ibm:
        command.extend(["-m", LEVELS])
    result = subprocess.run(command,
                            input=jpeg, stdout=subprocess.PIPE, check=True, timeout=30)
    art = result.stdout.decode("ascii").rstrip("\n")
    if not art.strip() or any(len(row) != width for row in art.splitlines()):
        raise ValueError("Unexpected converter output")
    return art.translate(BLOCKS) if ibm else art


def collect(subject, folder, limit=3, offset=0, ibm=True, width=480):
    query = urlencode(dict(q=subject, tags="true", departmentId=9,
                           hasImages="true", limit=25, offset=offset))
    ids = json.loads(fetch(BASE + "v1.1/search?" + query))["objectIDs"] or []
    return import_ids(ids, folder, limit, ibm, width)


def read_record(path):
    """Read a record by its original JSON name or its gzip filename."""
    path = Path(path)
    compressed = path if path.suffix == ".gz" else Path(f"{path}.gz")
    if compressed.exists():
        with gzip.open(compressed, "rt", encoding="utf8") as stream:
            return json.load(stream)
    return json.loads(compressed.with_suffix("").read_text(encoding="utf8"))


def import_ids(ids, folder, limit, ibm=True, width=480):
    suffix = ("-ibm" if ibm else "") + (f"-{width}" if width != 120 else "")

    def save(oid):
        target = folder / f"{oid}{suffix}.json.gz"
        if target.exists() or target.with_suffix("").exists():
            return 0
        try:
            work = json.loads(fetch(BASE + f"v1/objects/{oid}"))
            if not eligible(work):
                return 0
            record = {key: work.get(key) for key in (
                "objectID", "title", "artistDisplayName", "objectDate", "medium",
                "objectURL", "tags", "isPublicDomain")}
            record["ascii"] = convert(fetch(work["primaryImageSmall"]), ibm=ibm, width=width)
        except HTTPError as exc:
            if exc.code != 404:
                raise
            print("Skipping missing Met record or image", oid)
            return 0
        folder.mkdir(parents=True, exist_ok=True)
        temp = target.with_suffix(".tmp")
        with gzip.open(temp, "wt", encoding="utf8") as stream:
            json.dump(record, stream, ensure_ascii=False)
        temp.replace(target)
        print(oid, record["title"])
        return 1

    added = 0
    pending = list(dict.fromkeys(ids))
    with ThreadPoolExecutor(max_workers=8) as pool:
        while pending and added < limit:
            batch = min(8, limit - added)
            added += sum(pool.map(save, pending[:batch]))
            pending = pending[batch:]
    return added


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("subject", nargs="?")
    parser.add_argument("--ids", type=Path, help="File with one Met object ID per line")
    parser.add_argument("--width", type=int, choices=(120, 240, 480), default=480)
    parser.add_argument("--offset", type=int, default=0)
    parser.add_argument("--limit", type=int, default=3)
    parser.add_argument("--ibm", action=argparse.BooleanOptionalAction, default=True, help="Use IBM block shading")
    args = parser.parse_args()
    if bool(args.subject) == bool(args.ids) or args.limit < 1 or args.offset < 0:
        parser.error("Choose a subject or --ids, positive limit and nonnegative offset")
    folder = Path("collection")
    if args.ids:
        ids = [int(line) for line in args.ids.read_text().splitlines() if line.strip()]
        count = import_ids(ids[args.offset:], folder, args.limit, args.ibm, args.width)
    else:
        count = collect(args.subject, folder, args.limit, args.offset, args.ibm, args.width)
    print("Added", count)
