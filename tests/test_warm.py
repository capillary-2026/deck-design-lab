import json
from pathlib import Path
import sys
import unittest
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from design_round import plan, build_briefs
from check_typography import analyze, TOKENS


class WarmDesign(unittest.TestCase):
    def setUp(self):
        self.spec = json.loads((ROOT / 'examples/scientific_investor.json').read_text(encoding='utf-8'))

    def test_inherits_brand_without_changing_default(self):
        warm = plan(self.spec)
        standard = plan(dict(self.spec, profile='unified'))
        self.assertEqual(warm['style']['palette']['paper'], '#F2EDE3')
        self.assertEqual(warm['style']['fonts']['zh'], 'PingFang SC')
        self.assertEqual(warm['style']['fonts']['enTitle'], 'Avenir Next')
        self.assertEqual(warm['style']['logo'], standard['style']['logo'])
        self.assertEqual(warm['pages'], standard['pages'])
        self.assertEqual(plan(self.spec, template=True)['style'], {})

    def test_blind_lock_and_scoped_material(self):
        select, briefs, lock = build_briefs(self.spec, blind=True)
        self.assertEqual(lock['profile'], 'r2-warm')
        self.assertEqual(select['sent'], 0)
        self.assertEqual(len(briefs), 3)
        self.assertEqual(len(set(briefs.values())), 1)
        body = next(iter(briefs.values())).decode()
        self.assertIn('#F2EDE3', body)
        self.assertNotIn('composition', body)
        self.assertNotIn(self.spec['slides'][0]['source'], body)

    def test_warm_pdf_styles(self):
        document = ET.fromstring('<pdf2xml><page number="1"><fontspec id="0" family="PingFangSC" '
                                 'color="#172D30" size="57"/><text font="0">Test</text></page></pdf2xml>')
        data = json.loads(TOKENS.read_text(encoding='utf-8'))
        self.assertFalse(analyze(document, data, warm=True)['needsReview'])
        self.assertTrue(analyze(document, data, unified=True)['needsReview'])

    def test_example_math(self):
        data = self.spec['slides'][1]
        start, end = data['chart']['series'][0]
        a, b = [int(r[1]) for r in data['table'][1:]]
        self.assertEqual((end - start) * 100 / start, 50)
        self.assertEqual((b - a) * 100 / a, -20)
