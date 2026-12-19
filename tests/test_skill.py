"""Offline smoke tests, all inputs are synthetic. Run from the repository root."""
import copy
import io
import json
import sys
import unittest
from pathlib import Path
from zipfile import ZipFile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from check_story import check_plan, worksheet
from inspect_deck import R

class Plans(unittest.TestCase):
    def setUp(self):
        self.spec=json.loads((ROOT/'examples/storyline_spec.json').read_text(encoding='utf-8'))
        self.chart=self.spec['slides'][1]['chart']

    def test_supplied_example(self):
        self.assertEqual(check_plan(self.spec),[])
        a,b=self.chart['series'][0]
        self.assertAlmostEqual((b-a)*100,6)

    def test_undocumented_observations(self):
        for key in ('unit','population','period','basis'):
            with self.subTest(field=key):
                broken=copy.deepcopy(self.spec)
                del broken['slides'][1]['chart'][key]
                self.assertTrue(check_plan(broken))

    def test_wrong_category_count(self):
        self.chart['categories'].append('四季度')
        self.assertTrue(check_plan(self.spec))

    def test_boolean_and_nonfinite_values(self):
        for v in [True,False,float('nan'),float('inf'),'90%']:
            with self.subTest(value=v):
                self.chart['series'][0][1]=v
                self.assertTrue(check_plan(self.spec))

    def test_unregistered_layout_and_unknown_mode(self):
        self.spec['mode']='fiction'
        self.spec['slides'][0]['layout']='missing'
        self.assertGreaterEqual(len(check_plan(self.spec)),2)

    def test_ragged_table(self):
        self.spec['slides'][2]['table'][1].pop()
        self.assertTrue(check_plan(self.spec))

    def test_reject_malformed_checks(self):
        for v in [None,'one word',[],[' ']]:
            self.spec['slides'][0]['check']=v
            self.assertTrue(check_plan(self.spec))

class Workbooks(unittest.TestCase):
    def fixture(self,source=True):
        # Only the workbook parts exercised by the reader, all in memory.
        buffer=io.BytesIO()
        ns=R[1:].split('}')[0]
        label='Source: fictional' if source else 'no attribution'
        with ZipFile(buffer,'w') as z:
            z.writestr('xl/workbook.xml',f'<workbook xmlns:r="{ns}"><sheet name="Data here" r:id="id1"/></workbook>')
            z.writestr('xl/_rels/workbook.xml.rels','<Relationships><Relationship Id="id1" Target="worksheets/sheet1.xml"/></Relationships>')
            z.writestr('xl/worksheets/sheet1.xml',f'<worksheet><c r="A2" t="inlineStr"><is><t>{label}</t></is></c><c r="B2"><v>0.84</v></c><c r="B3"><v>0.9</v></c></worksheet>')
        buffer.seek(0)
        return ZipFile(buffer)

    def test_quoted_sheet_and_preserved_order(self):
        with self.fixture() as book:
            self.assertEqual(worksheet(book,"'Data here'!$B$2:$B$3"),['0.84','0.9'])

    def test_missing_source(self):
        with self.fixture(False) as book, self.assertRaises(ValueError):
            worksheet(book,"'Data here'!B2:B3")

    def test_decline_non_linear_range(self):
        with self.fixture() as book, self.assertRaises(ValueError):
            worksheet(book,"'Data here'!A2:B3")

if __name__=='__main__':
    unittest.main()
