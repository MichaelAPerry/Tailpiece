from pathlib import Path
import tempfile
import unittest
from zipfile import ZipFile
from writer.package import bundle
from writer.pack import SHADE


class WriterChecks(unittest.TestCase):
    def test_guides(self):
        names = set()
        for row in Path("writer/letters.txt").read_text(encoding="utf8").splitlines():
            fields = row.split("|")
            self.assertEqual(len(fields), 5)
            self.assertTrue(all(fields))
            names.add(fields[0])
        self.assertEqual(len(names), 27)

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
