import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile
from xml.etree import ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from check_revision import compare, snapshot, tokens, series_cache


class Revision(unittest.TestCase):
    def test_precision_and_units(self):
        reference = tokens('给药后第 7 天，2.0 mg/眼')
        self.assertEqual(reference, tokens('给药后第７天 2.0 mg/眼'))
        for alternative in ('造模后第 7 天 2.0 mg/眼', '给药后第 7 天 2 mg/眼',
                            '给药后第 7 天 2.0 μg/眼', '给药后第 6 天 2.0 mg/眼'):
            self.assertNotEqual(reference, tokens(alternative))
        self.assertNotEqual(tokens('−3.2%'), tokens('3.2%'))
        self.assertNotEqual(tokens('9/12'), tokens('12/9'))

    def test_cache_precision_and_labels(self):
        def series(x, name='A'):
            tree = ET.fromstring(f'<chart><ser><tx><v>{name}</v></tx><val><numCache>'
                                 f'<pt idx="0"><v>{x}</v></pt></numCache></val></ser></chart>')
            return series_cache(tree)
        self.assertEqual(series('4E-3'), series('0.004'))
        self.assertNotEqual(series('4E-3'), series('0.04'))
        self.assertNotEqual(series(3), series(3, 'B'))

    def deck(self, text='保密示例', number='5', image=b'pic', note='text', crop=0, book=b'book', year=2022):
        # Minimal local parts for exercising the reader, not a presentation to distribute.
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder) / 'sample.pptx'
            ns = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
            with zipfile.ZipFile(out, 'w') as f:
                f.writestr('ppt/presentation.xml', f'<p xmlns:r="{ns}"><sldIdLst><sldId r:id="s"/></sldIdLst></p>')
                f.writestr('ppt/_rels/presentation.xml.rels',
                           '<r><l Id="s" Type="slide" Target="s.xml"/></r>')
                f.writestr('ppt/s.xml',
                           f'<s xmlns:r="{ns}"><sp><p><t>{text}</t></p></sp>'
                           f'<tbl><tr><tc><p><t>{number} ng/g</t></p></tc></tr></tbl>'
                           f'<pic><blip r:embed="i"/><srcRect l="{crop}"/></pic><chart r:id="c"/></s>')
                f.writestr('ppt/_rels/s.xml.rels', '<r><l Id="i" Type="image" Target="p.png"/>'
                           '<l Id="n" Type="notesSlide" Target="n.xml"/>'
                           '<l Id="c" Type="chart" Target="c.xml"/></r>')
                f.writestr('ppt/c.xml', f'<chart xmlns:r="{ns}"><ser><val><numCache><pt idx="0">'
                           '<v>2</v></pt></numCache></val></ser><externalData r:id="b"/></chart>')
                f.writestr('ppt/_rels/c.xml.rels','<r><l Id="b" Type="package" Target="d.xlsx"/></r>')
                memory = io.BytesIO()
                with zipfile.ZipFile(memory, 'w') as archive:
                    info = zipfile.ZipInfo('xl/worksheets/sheet1.xml', (year, 1, 1, 0, 0, 0))
                    archive.writestr(info, book)
                f.writestr('ppt/d.xlsx', memory.getvalue())
                f.writestr('ppt/p.png', image)
                f.writestr('ppt/n.xml', f'<s><p><t>{note}</t></p></s>')
            return snapshot(out)

    def test_identical_and_edit_only(self):
        baseline = self.deck()
        self.assertFalse(compare(baseline, self.deck())['needs_review'])
        change = compare(baseline, self.deck(text='正式表述'))
        self.assertEqual(change['differences'][0]['changed'], ['body'])
        self.assertNotIn('保密示例', json.dumps(change, ensure_ascii=False))

    def test_data_and_notes(self):
        changed = compare(self.deck(), self.deck(number='7', note='第 3 周'))
        self.assertEqual(set(changed['differences'][0]['changed']),
                         {'tables','table_metrics','notes','note_metrics'})

    def test_zip_metadata_does_not_change_data(self):
        self.assertFalse(compare(self.deck(), self.deck(year=2025))['needs_review'])

    def test_images_and_sheets(self):
        for item in (dict(crop=1), dict(image=b'other')):
            result = compare(self.deck(), self.deck(**item))
            self.assertEqual(result['differences'][0]['changed'], ['pictures'])
        result = compare(self.deck(), self.deck(book=b'other'))
        self.assertEqual(result['differences'][0]['changed'], ['embedded_files'])

    def test_slide_order_and_count(self):
        a, b = self.deck(), self.deck(text='new')
        self.assertEqual(len(compare(a+b, b+a)['differences']), 2)
        self.assertEqual(compare(a+b, a)['differences'][0]['changed'], ['removed'])
