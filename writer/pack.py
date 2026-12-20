"""Compile existing offline records into a single seekable print library."""
import csv
import gzip
import json
from pathlib import Path
import sys
from zipfile import ZipFile, ZIP_DEFLATED

HOME = Path(__file__).resolve().parent.parent
BASE = HOME / "collection"
SHADE = str.maketrans(" ░▒▓█", "\x00\x01\x02\x03\x04")


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        yield from csv.DictReader(stream)


def plain(value):
    if isinstance(value, list):
        value = ", ".join(plain(item) for item in value)
    if isinstance(value, dict):
        value = value.get("term", "")
    return " ".join(str(value or "").split())


def library(target):
    crops = {r["media"]: r for r in rows(HOME / "samples/smithsonian-scenes.csv")}
    qc = {r["file"]: r["flags"] for r in rows(BASE / "smithsonian/qc.csv")}
    files = sorted((BASE / "smithsonian/art").glob("*.json.gz"))
    files += sorted(BASE.glob("*-ibm-480.json*"))
    index = []
    with ZipFile(target, "w", compression=ZIP_DEFLATED, compresslevel=6) as pack:
        for path in files:
            with (gzip.open if path.suffix == ".gz" else open)(path, "rt", encoding="utf8") as file:
                work = json.load(file)
            if "mediaID" in work:
                if work["license"] != "CC0":
                    continue
                key = work["mediaID"]
                flags = qc[path.name]
                source = work["source"]
            else:
                if work.get("isPublicDomain") is not True:
                    continue
                key = "MET-" + str(work["objectID"])
                source = "The Metropolitan Museum of Art"
                flags = "Not screened"
            art = work["ascii"]
            if not art.strip():
                continue
            if key in crops:
                box = crops[key]
                x,y,r,b = [int(box[f]) for f in ("left","top","right","bottom")]
                art = "\n".join(row[x:r] for row in art.splitlines()[y:b])
            lines = art.splitlines()
            width = len(lines[0])
            assert all(len(row) == width for row in lines) and set(art) <= set(" ░▒▓█\n")
            data = "".join(lines).translate(SHADE).encode("ascii")
            pack.writestr(str(len(index)), data)
            fields = [key, work["title"] or "Untitled", work.get("artistDisplayName"),
                      work.get("tags"), source, work.get("objectURL"), flags,
                      2 if key in crops else (1 if not flags else "0"), width]
            index.append("\t".join(map(plain, fields)))
        pack.writestr("index.tsv", "\n".join(index).encode("utf8"))
    print(len(index), "illustrations,", target.stat().st_size, "bytes")


if __name__ == "__main__":
    library(Path(sys.argv[1]))
