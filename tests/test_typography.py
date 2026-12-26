import json
from pathlib import Path
import sys
import unittest
from xml.etree import ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from check_typography import TOKENS, analyze, family


def summary(pages, strict=False):
    root = ET.Element('pdf2xml')
    for number, entries in enumerate(pages, 1):
        page = ET.SubElement(root, 'page', number=str(number))
        for i, (font, color, pt) in enumerate(entries):
            ET.SubElement(page, 'fontspec', id=str(i), family=font, color=color, size=str(pt * 2))
            ET.SubElement(page, 'text', font=str(i)).text = 'Sample'
    return analyze(root, json.loads(TOKENS.read_text(encoding='utf-8')), strict)


class Typography(unittest.TestCase):
    def test_faces_and_inverse(self):
        self.assertFalse(summary([[('AAAAAA+Arial-BoldMT','#143441',30),('ArialMT','#143441',16)],
                                  [('ArialMT','#ffffff',10.5)]], True)['needsReview'])
        self.assertEqual(family('STHeitiSC-Light-1'), family('STHeitiSC-Medium-1'))
        self.assertNotEqual(family('ArialNarrow-Bold'), family('ArialMT'))

    def test_color_and_family(self):
        r = summary([[('Arial','#143441',16), ('Georgia','#888888',16)]])
        self.assertEqual(len(r['pages'][0]['review']), 2)

    def test_cross_page_limit(self):
        self.assertTrue(summary([[(n,'#143441',16)] for n in 'ABCD'])['review'])
        self.assertFalse(summary([[(n,'#143441',16)] for n in 'ABC'])['needsReview'])

    def test_flat_or_missing_input(self):
        self.assertTrue(summary([[]])['needsReview'])
        with self.assertRaises(ValueError):
            summary([])

    def test_mismatched_style(self):
        self.assertTrue(summary([[('Arial','#000000',17)]], True)['needsReview'])
        self.assertFalse(summary([[('Arial','#000000',17)]])['needsReview'])
