import gzip
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

import smithsonian as si


def example(access="CC0", title="Forest"):
    item = dict(type="Images", usage=dict(access=access), content="preview",
                idsId="SAAM-example")
    desc = dict(record_ID="work", title={"content": title},
                online_media=dict(media=[item]), guid="https://example.org/work")
    return dict(content=dict(descriptiveNonRepeating=desc,
                             indexedStructured=dict(object_type=["Woodcuts"])))


class SmithsonianTests(unittest.TestCase):
    def test_image_rights_and_relevance(self):
        self.assertEqual(si.candidate(example())['license'], 'CC0')
        self.assertIsNone(si.candidate(example('restricted')))
        self.assertIsNone(si.candidate(example(title='Portrait in a forest')))
        self.assertIsNone(si.candidate(example(title='Still life')))

    def test_paths(self):
        self.assertEqual(si.media_key('CHSDM-test'), 'media/chsdm/CHSDM-test.jpg')
        with self.assertRaises(ValueError):
            si.media_key('SAAM-../x')

    def test_gzip_and_resume(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(si, 'ROOT', Path(tmp)), \
                patch.object(si, 'get', return_value=b'jpeg') as get, \
                patch('tailpiece.convert', return_value='█' * 480):
            (si.ROOT / 'art').mkdir()
            record = si.candidate(example())
            si.save(record)
            si.save(record)
            get.assert_called_once()
            files = list((si.ROOT / 'art').iterdir())
            self.assertEqual(len(files), 1)
            with gzip.open(files[0]) as f:
                self.assertEqual(json.load(f)['ascii'], '█' * 480)

    def test_halt(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(si, 'ROOT', Path(tmp)), \
                patch.object(si, 'stop', si.threading.Event()), \
                patch.object(si, 'urlopen', side_effect=HTTPError('url', 403, '', {}, None)) as fetch:
            with self.assertRaises(HTTPError):
                si.get('test')
            with self.assertRaises(RuntimeError):
                si.get('test')
            fetch.assert_called_once()


class QCChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            import smithsonian_qc
        except ModuleNotFoundError as exc:
            if exc.name not in ('numpy', 'PIL'):
                raise
            raise unittest.SkipTest('Install NumPy and Pillow for offline QC')
        cls.qc = smithsonian_qc

    def test_character_validation(self):
        for bad in ('', 'a' * 480, '█' * 479):
            with self.assertRaises(ValueError):
                self.qc.cells(bad)
        self.assertEqual(self.qc.cells(' ░▒▓█' * 96)[0, :5].tolist(), [0, 1, 2, 3, 4])

    def test_screen(self):
        row = '█' * 480
        blank = ' ' * 480
        for lines, expected in (([row]*60, 'dark'), ([blank]*70, 'blank'),
                                ([row]*30+[blank]*10+[row]*30, 'possible panels')):
            flags, _, _ = self.qc.analyze(self.qc.cells('\n'.join(lines)))
            self.assertIn(expected, flags)


class SceneChecks(unittest.TestCase):
    def test_bounds(self):
        record = dict(mediaID='a', ascii='░▒▓█\n█▓▒░')
        bounds = dict(media='a', left=1, right=3, top=0, bottom=2)
        self.assertEqual(si.scene_art(record, bounds), '▒▓\n▓▒')
        with self.assertRaises(ValueError):
            si.scene_art(record, dict(bounds, media='b'))

    def test_selection_ids(self):
        import csv
        with open('samples/smithsonian-scenes.csv') as f:
            selected = [r['media'] for r in csv.DictReader(f)]
        self.assertEqual(selected, Path('samples/smithsonian-scenes.txt').read_text().splitlines())
        self.assertEqual(len(set(selected)), len(selected))
