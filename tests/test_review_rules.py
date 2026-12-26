"""Offline regression cases, using fictional counts and ordinary chart fragments."""
from pathlib import Path
from xml.etree import ElementTree as ET
import json
import unittest
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from check_story import check_plan
from review_rules import check_name, cache_values


class DecisionTest(unittest.TestCase):
    def setUp(self):
        self.plan = json.loads((Path(__file__).resolve().parents[1] /
                                'examples/review_gate.json').read_text(encoding='utf-8'))
        self.slide = self.plan['slides'][0]
        self.chart = self.slide['chart']
        self.gate = self.chart['rate_gate']

    def scenario(self, a, b, met, valid=True):
        self.gate['counts'] = [a,b]
        for series,(x,n) in zip(self.chart['series'],[a,b]):
            series[1] = x/n
        self.slide['title'] = self.gate['title_met' if met else 'title_missed']
        self.assertEqual(not check_plan(self.plan), valid)

    def test_base(self): self.assertFalse(check_plan(self.plan))
    def test_mean_is_not_each(self): self.scenario([94,100],[96,100],True,False)
    def test_correct_missed(self): self.scenario([94,100],[96,100],False)
    def test_equal(self): self.scenario([95,100],[95,100],True)
    def test_stale_title(self): self.scenario([95,100],[95,100],False,False)
    def test_round(self): self.scenario([949,1000],[96,100],True,False)
    def test_fraction(self): self.scenario([19,20],[49,50],True)
    def test_denominator(self):
        self.gate['counts'][0] = [0,0]
        self.assertTrue(check_plan(self.plan))
    def test_value(self):
        self.chart['series'][0][1]=.95
        self.assertTrue(check_plan(self.plan))
    def test_series_missing(self):
        self.chart['series_names'].pop()
        self.assertTrue(check_plan(self.plan))
    def test_no_gate(self):
        del self.chart['rate_gate'], self.chart['series_names']
        self.assertFalse(check_plan(self.plan))
    def test_ambiguous_time(self):
        self.chart['categories'][0]='5 月'
        self.assertTrue(check_plan(self.plan))


class ChartTest(unittest.TestCase):
    @staticmethod
    def read(idx=(0,1), n=2):
        cache = ET.fromstring(f'<cat><strRef><strCache><ptCount val="{n}"/>' +
                              ''.join(f'<pt idx="{i}"><v>{i}</v></pt>' for i in idx) +
                              '</strCache></strRef></cat>')
        return cache_values(cache,2,'cat')

    def test_reverse(self): self.assertEqual(self.read((1,0)), ['0','1'])
    def test_duplicate(self): self.assertRaises(ValueError,self.read,(0,0))
    def test_gap(self): self.assertRaises(ValueError,self.read,(0,2))
    def test_wrong_count(self): self.assertRaises(ValueError,self.read,(0,1),3)
    def test_missing(self): self.assertRaises(ValueError,self.read,(0,))
    def test_swapped(self):
        ser=ET.fromstring('<ser><tx><v>乙站</v></tx></ser>')
        self.assertRaises(ValueError,check_name,ser,'甲站',None)
    def test_direct(self):
        check_name(ET.fromstring('<ser><tx><v>甲站</v></tx></ser>'),'甲站',None)
    def test_linked(self):
        ser=ET.fromstring('<ser><tx><strRef><f>Data!$A$1</f><strCache><ptCount val="1"/>'
                          '<pt idx="0"><v>甲站</v></pt></strCache></strRef></tx></ser>')
        check_name(ser,'甲站',lambda f:['甲站'])
        self.assertRaises(ValueError,check_name,ser,'甲站',lambda f:['乙站'])


if __name__ == '__main__':
    unittest.main()
