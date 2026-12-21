import base64
import json
from pathlib import Path
import re
import runpy
import tempfile
import unittest
from zipfile import ZipFile
import zlib

web = runpy.run_path(str(Path(__file__).parent / 'site/build_web.py'))


class BrowserBuild(unittest.TestCase):
    def test_subset(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'tiny.tpa'
            output = path.with_suffix('.html')
            gull = 'CHSDM-553BBD3874CA2-000001'
            rows = [('zero', 'birds waves winter', 0), ('z', 'birds', 1),
                    ('b', 'birds winds', 1), (gull, "Grey Cap'd Gull, Plate 29 from Birds of Western Africa", 0),
                    ('r', '</script>', 2), ('a', 'bird', 1),
                    ('x', 'birds winter', 1)]
            with ZipFile(path, 'w') as archive:
                index = []
                for i, (key, title, rank) in enumerate(rows):
                    index.append(f'{key}\t{title}\tArtist\tsea\tMuseum\thttps://example.org\t\t{rank}\t5')
                    archive.writestr(str(i), bytes(range(5)) * (i + 1))
                archive.writestr('index.tsv', '\n'.join(index))
            web['build'](path, 4, output)
            data = json.loads(re.search(r'id="library">(.*?)</script>',
                                        output.read_text()).group(1))
            self.assertEqual(len(data['guides']), 12)
            self.assertEqual([a['id'] for a in data['pictures']], [gull, 'r', 'a', 'x'])
            for a, index in zip(data['pictures'], [3, 4, 5, 6]):
                self.assertEqual(zlib.decompress(base64.b64decode(a['data']), -15),
                                 bytes(range(5)) * (index + 1))


class BrowserPrint(unittest.TestCase):
    def test_direct_pdf(self):
        """Print from the editor without opening Preview or using the Print button."""
        from io import BytesIO
        import os
        try:
            from playwright.sync_api import sync_playwright
            from pypdf import PdfReader
        except ImportError:
            self.skipTest("Install playwright and pypdf for the Chromium print check")
        path = Path(__file__).resolve().parent / 'site/write.html'
        if not path.exists():
            self.skipTest("Build site/write.html first")
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH'))
            page = browser.new_page()
            page.goto(path.as_uri())
            page.fill('#date', '')
            page.select_option('#guide', 'Congratulations')
            page.fill('#search', 'CHSDM-553BBD3874CA2-000001')
            page.locator('#gallery button').first.click()
            page.wait_for_selector('.sheet canvas', state='attached')
            letter = 'Dear Jo,\n\n' + 'We saw the gull again this morning. ' * 100 + '\n\nLove, Pat'
            page.fill('#letter', letter)
            pdf = PdfReader(BytesIO(page.pdf(format='Letter')))
            self.assertGreater(len(pdf.pages), 1)
            self.assertEqual(len(pdf.pages), page.locator('.sheet').count())
            text = '\n'.join(sheet.extract_text() for sheet in pdf.pages)
            self.assertNotIn('words', text)
            self.assertNotIn('Letter guide', text)
            self.assertEqual(text.split(), letter.split())
            self.assertEqual(len(pdf.pages[-1].images), 1)
            browser.close()
