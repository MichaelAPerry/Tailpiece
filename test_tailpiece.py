import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import tailpiece

PRINT = dict(objectID=1, department="Drawings and Prints", medium="Etching",
             isPublicDomain=True, primaryImageSmall="https://images.metmuseum.org/a.jpg")


class ImportTests(unittest.TestCase):
    def test_filters(self):
        self.assertTrue(tailpiece.eligible(PRINT))
        for change in [dict(isPublicDomain=False), dict(primaryImageSmall=""),
                       dict(medium="Watercolor"), dict(department="Asian Art")]:
            self.assertFalse(tailpiece.eligible(PRINT | change))

    def test_no_image_for_rejected_work(self):
        with patch("tailpiece.fetch", side_effect=['{"objectIDs":[1]}', '{}']):
            with TemporaryDirectory() as folder:
                self.assertEqual(tailpiece.collect("trees", Path(folder)), 0)

    def test_offline_record_and_skip(self):
        search = '{"objectIDs":[1]}'
        with TemporaryDirectory() as path, patch("tailpiece.convert", return_value=" ░▒▓█"), \
                patch("tailpiece.fetch", side_effect=[search, json.dumps(PRINT), b"jpeg", search]):
            folder = Path(path)
            self.assertEqual(tailpiece.collect("trees", folder), 1)
            self.assertEqual(tailpiece.collect("trees", folder), 0)
            self.assertEqual(list(folder.iterdir()), [folder / "1-ibm-480.json.gz"])
            self.assertEqual(tailpiece.read_record(folder / "1-ibm-480.json")["ascii"], " ░▒▓█")

    def test_bad_download(self):
        with self.assertRaises(ValueError):
            tailpiece.convert(b"error")

    def test_stale_search_hit(self):
        missing = tailpiece.HTTPError("url", 404, "missing", {}, None)
        with TemporaryDirectory() as path, patch("tailpiece.fetch", side_effect=[
                '{"objectIDs":[1,2]}', missing, '{}']) as fetch:
            self.assertEqual(tailpiece.collect("trees", Path(path)), 0)
            self.assertEqual(fetch.call_count, 3)

    def test_ibm_shades(self):
        with patch("tailpiece.subprocess.run") as run:
            run.return_value.stdout = b"0CGKN" * 96 + b"\n"
            self.assertEqual(tailpiece.convert(b"\xff\xd8", ibm=True), " ░▒▓█" * 96)

    def test_old_width_and_plain_ascii(self):
        with patch("tailpiece.subprocess.run") as run:
            run.return_value.stdout = b"#" * 120
            self.assertEqual(tailpiece.convert(b"\xff\xd8", False, 120), "#" * 120)
            with self.assertRaises(ValueError):
                tailpiece.convert(b"\xff\xd8")

    def test_shared_spacing(self):
        with patch("tailpiece._next_start", 0), patch("tailpiece.urlopen"), \
                patch("tailpiece.time.monotonic", return_value=0), \
                patch("tailpiece.time.sleep") as sleep:
            tailpiece.fetch(tailpiece.BASE)
            tailpiece.fetch(PRINT["primaryImageSmall"])
            sleep.assert_called_once_with(0.025)

    def test_legacy_json(self):
        with TemporaryDirectory() as path, patch("tailpiece.fetch") as fetch:
            old = Path(path) / "1-ibm-480.json"
            old.write_text(json.dumps(PRINT))
            self.assertEqual(tailpiece.import_ids([1], Path(path), 1), 0)
            fetch.assert_not_called()
            self.assertEqual(tailpiece.read_record(old), PRINT)
