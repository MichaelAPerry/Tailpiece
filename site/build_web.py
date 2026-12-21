"""Package the writer and an illustrated subset into one offline page."""
import argparse
import base64
import json
from pathlib import Path
import re
from zipfile import ZipFile
import zlib

SITE = Path(__file__).resolve().parent
WRITER = SITE.parent / "writer"
# Grey Cap'd Gull, Plate 29 from Birds of Western Africa was printed and
# approved for the landing page despite the automatic "possible panels" flag.
APPROVED_EXCEPTIONS = {"CHSDM-553BBD3874CA2-000001"}


def tokens(text):
    return {w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith("ss") else w
            for w in re.findall(r"[^\W_]+", text.lower())}


def select(archive, count, families):
    topics = tokens(" ".join(families))
    rows = archive.read("index.tsv").decode("utf-8-sig").splitlines()
    candidates = []
    for i, row in enumerate(rows):
        key, title, artist, tags, museum, url, flags, rank, width = row.split("\t")
        rank = int(rank)
        if rank not in (1, 2) and key not in APPROVED_EXCEPTIONS:
            continue
        hits = len(topics & tokens(title + " " + tags)) if rank == 1 else 0
        priority = (key not in APPROVED_EXCEPTIONS, -rank, -hits, key)
        art = dict(id=key, title=title, artist=artist, tags=tags, museum=museum,
                   url=url, flags=flags, rank=rank, width=int(width))
        candidates.append((priority, i, art))

    chosen = sorted(candidates)[:count]
    for _, i, art in sorted(chosen, key=lambda item: item[1]):
        cells = archive.read(str(i))
        if art["width"] < 1 or not cells or len(cells) % art["width"] or max(cells) > 4:
            raise ValueError("Invalid picture " + art["id"])
        encoder = zlib.compressobj(wbits=-15)
        raw = encoder.compress(cells) + encoder.flush()
        art["data"] = base64.b64encode(raw).decode("ascii")
        yield art


def build(source, count=1000, output=SITE / "write.html"):
    library = (WRITER / "Library.cs").read_text(encoding="utf8")
    families = re.findall(r'"([^"]+)"', library.split("Families = {")[1].split("};")[0])
    ignore = library.split('Ignore = Tokens("')[1].split('"')[0]
    guides = [line.split("|") for line in
              (WRITER / "letters.txt").read_text(encoding="utf8").splitlines()]
    with ZipFile(source) as archive:
        pictures = list(select(archive, count, families))
    data = json.dumps(dict(families=families, ignore=ignore, guides=guides, pictures=pictures),
                      separators=(",", ":")).replace("<", r"\u003c")
    template = (SITE / "write.src.html").read_text(encoding="utf8")
    output.write_text(template.replace("@LIBRARY@", data), encoding="utf8")
    print(len(pictures), "pictures,", output.stat().st_size, "bytes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive")
    parser.add_argument("--count", type=int, default=1000)
    args = parser.parse_args()
    if args.count < 1:
        parser.error("--count must be positive")
    build(args.archive, args.count)
