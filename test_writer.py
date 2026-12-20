from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import json
from writer import pack
from zipfile import ZipFile
from writer.package import bundle
from writer.pack import SHADE


class WriterChecks(unittest.TestCase):
    def test_guides(self):
        names = set()
        for row in Path("writer/letters.txt").read_text(encoding="utf8").splitlines():
            fields = row.split("|")
            self.assertEqual(len(fields), 6)
            self.assertTrue(all(fields))
            self.assertIn(fields[5].split(",")[0], {"Crowther", "Post", "Carroll"})
            names.add(fields[0])
        self.assertEqual(len(names), 12)

    def test_extend_library(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(pack, "BASE", Path(folder)):
            base = Path(folder) / "Artwork.tpa"
            target = Path(folder) / "Expanded.tpa"
            def record(key, art):
                data = dict(title="Bird", objectID=key, isPublicDomain=True, ascii=art)
                (Path(folder) / f"{key}-ibm-480.json").write_text(json.dumps(data))
            record(1, "█ ")
            pack.library(base)
            record(1, "░░")
            record(2, "▒▒")
            pack.library(target, base)
            with ZipFile(target) as z:
                self.assertEqual(z.read("0"), bytes([4,0]))
                self.assertEqual(z.read("1"), bytes([2,2]))
                self.assertEqual(len(z.read("index.tsv").splitlines()), 2)
            with self.assertRaises(FileExistsError):
                pack.library(base, base)

    def test_shades(self):
        self.assertEqual(" ░▒▓█".translate(SHADE).encode("ascii"), bytes(range(5)))

    def test_only_distributable_files(self):
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            (folder / "Letters").mkdir()
            for path in ("Tailpiece.exe", "Artwork.tpa", "Readme.txt",
                         "Letters/private.letter", "check.log"):
                (folder / path).write_text("test")
            target = folder / "test.zip"
            bundle(folder, target)
            with ZipFile(target) as z:
                self.assertEqual(set(z.namelist()), {
                    "Tailpiece/Tailpiece.exe", "Tailpiece/Artwork.tpa",
                    "Tailpiece/Readme.txt", "Tailpiece/Letters/"})
