"""Bundle only program assets, never saved letters or test output."""
import argparse
from pathlib import Path
from zipfile import ZipFile, ZIP_STORED


def bundle(directory, target):
    with ZipFile(target, "w", compression=ZIP_STORED) as archive:
        archive.writestr("Tailpiece/Letters/", "")
        for name in ("Tailpiece.exe", "Artwork.tpa", "Readme.txt"):
            archive.write(directory / name, "Tailpiece/" + name)
    with ZipFile(target) as archive:
        if archive.testzip() is not None:
            raise ValueError("Archive verification failed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    parser.add_argument("target", type=Path)
    args = parser.parse_args()
    bundle(args.directory, args.target)
