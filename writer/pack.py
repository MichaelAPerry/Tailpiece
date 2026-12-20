"""Compile existing offline records into a single seekable print library."""
import csv
import gzip
import json
from pathlib import Path
import argparse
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


def library(target, base=None):
    if base and target.exists():
        raise FileExistsError("Choose a new output file when extending a library")
    crops = {r["media"]: r for r in rows(HOME / "samples/smithsonian-scenes.csv")}
    qc_path = BASE / "smithsonian/qc.csv"
    qc = {r["file"]: r["flags"] for r in rows(qc_path)} if qc_path.exists() else {}
    files = sorted((BASE / "smithsonian/art").glob("*.json.gz"))
    files += sorted(BASE.glob("*-ibm-480.json*"))
    index = []
    seen = set()
    with ZipFile(target, "x" if base else "w", compression=ZIP_DEFLATED, compresslevel=6) as pack:
        if base:
            with ZipFile(base) as original:
                index = original.read("index.tsv").decode("utf8").splitlines()
                for entry, line in enumerate(index):
                    fields = line.split("\t")
                    if len(fields) != 9 or fields[0] in seen:
                        raise ValueError("Invalid library index")
                    seen.add(fields[0])
                    pack.writestr(str(entry), original.read(str(entry)))
        for path in files:
            with (gzip.open if path.suffix == ".gz" else open)(path, "rt", encoding="utf8") as file:
                work = json.load(file)
            if "mediaID" in work:
                if work["license"] != "CC0":
                    continue
                key = work["mediaID"]
                flags = qc.get(path.name, "Not screened")
                source = work["source"]
            else:
                if work.get("isPublicDomain") is not True:
                    continue
                key = "MET-" + str(work["objectID"])
                source = "The Metropolitan Museum of Art"
                flags = "Not screened"
            if key in seen:
                continue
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
            seen.add(key)
            pack.writestr(str(len(index)), data)
            fields = [key, work["title"] or "Untitled", work.get("artistDisplayName"),
                      work.get("tags"), source, work.get("objectURL"), flags,
                      2 if key in crops else (1 if not flags else "0"), width]
            index.append("\t".join(map(plain, fields)))
        pack.writestr("index.tsv", "\n".join(index).encode("utf8"))
    print(len(index), "illustrations,", target.stat().st_size, "bytes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", type=Path)
    parser.add_argument("--base", type=Path, help="Keep existing entries and add new IDs to a new archive")
    args = parser.parse_args()
    library(args.target, args.base)
