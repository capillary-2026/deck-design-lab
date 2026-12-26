"""Regression tests for project styles, routing, offline briefs and blind ballots."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from design_round import DESIGNERS, audit, load, plan, prepare, tally, TOKENS


class DesignRound(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.out = Path(temp.name)/"review"
        self.spec = load(ROOT/"examples/design_round.json")

    def mark_received(self):
        p = self.out/"decisions.json"
        rows = load(p)
        for role, row in rows.items():
            row.update(status="accepted", reviewer=role, response="synthetic reply",
                       reason="matches the agreed chart", retest="checked in preview")
        p.write_text(json.dumps(rows), encoding="utf-8")

    def test_approved_visual_parameters(self):
        s = plan(self.spec)
        self.assertEqual(s["profile"], "unified")
        self.assertEqual(s["style"]["grid"]["margin"], 72)
        self.assertEqual(s["style"]["fonts"]["enTitle"], "Arial")
        self.assertEqual(s["style"]["fonts"]["enBody"], "Arial")
        self.assertEqual(s["style"]["palette"]["paper"], "#FFFFFF")
        self.assertEqual(s["style"]["palette"]["blue"], "#0A6E96")
        self.assertEqual(s["style"]["palette"]["green"], "#5FB49B")
        self.assertEqual(s["style"]["logo"]["clearSpacePerSide"], 0.4)
        self.assertEqual(s["style"]["spacing"]["bodyLeading"], 1.15)
        self.assertEqual(s["style"]["typography"]["maxFamiliesPerDeck"], 3)
        self.assertIn(load(TOKENS)["version"], (ROOT/"SKILL.md").read_text(encoding="utf-8"))

    def test_default_stays_generic(self):
        generic = load(ROOT/"examples/storyline_spec.json")
        self.assertEqual(plan(generic)["profile"], "generic")
        self.assertEqual(plan(generic)["style"]["pt"], load(TOKENS)["modes"]["executive"])

    def test_template_wins(self):
        self.assertEqual(plan(self.spec, template=True)["style"], {})
        self.spec["template"] = "local brand deck"
        self.assertEqual(plan(self.spec)["profile"], "template")
        prepare(self.spec, self.out)
        body = (self.out/"Kimi.md").read_text(encoding="utf-8")
        self.assertNotIn("Georgia", body)
        self.assertNotIn("local brand deck", body)
        self.assertNotIn("composition", body)

    def test_roles_follow_page_type(self):
        self.spec["slides"].reverse()
        s = plan(self.spec)
        self.assertEqual(s["final_owner"], "host")
        self.assertEqual([p["lead"] for p in reversed(s["pages"])],
                         ["Kimi","DeepSeek","Kimi","DeepSeek"]+["Gemini"]*4+["Kimi"])

    def test_split_uses_limited_fields(self):
        self.spec["notes"] = "HOST_ONLY"
        self.spec["slides"][4]["chart"]["local"] = "HOST_ONLY"
        self.spec["slides"][0]["source"] = "HOST_ONLY"
        result = prepare(self.spec, self.out)
        self.assertEqual(result["sent"], 0)
        for role, pages in [("Kimi",[1,3,9]), ("DeepSeek",[2,4]), ("Gemini",[5,6,7,8])]:
            brief = (self.out/(role+".md")).read_text(encoding="utf-8")
            self.assertNotIn("HOST_ONLY", brief)
            data = json.loads(brief.split("\n\n",1)[1])
            self.assertEqual([s["page"] for s in data["slides"]], pages)

    def test_unified_split_contains_actual_art_direction(self):
        prepare(self.spec,self.out)
        for role in DESIGNERS:
            text = (self.out/(role+".md")).read_text(encoding="utf-8")
            pages = json.loads(text.split("\n\n",1)[1])["slides"]
            self.assertTrue(all(row.get("composition") and row.get("review") for row in pages))

    def test_blind_prompts_identical_no_identity_or_style_hint(self):
        prepare(self.spec, self.out, blind=True)
        texts = {(self.out/(r+".md")).read_text(encoding="utf-8") for r in DESIGNERS}
        self.assertEqual(len(texts), 1)
        text = texts.pop()
        for item in (*DESIGNERS,"Georgia","unified","composition"):
            self.assertNotIn(item, text)
        self.assertIn('"textColorsPerSlide": 1', text)
        self.assertIn('"familiesPerSlide": 1', text)
        self.assertIn('"minHeightPx": 25', text)
        self.assertEqual(text.count('"page":'),9)
        self.assertFalse(audit(self.spec, self.out)["complete"])

    def test_pending_and_finished(self):
        prepare(self.spec, self.out)
        self.assertEqual(set(audit(self.spec, self.out)["outstanding"]), set(DESIGNERS))
        self.mark_received()
        self.assertTrue(audit(self.spec, self.out)["complete"])
        with self.assertRaises(FileExistsError):
            prepare(self.spec, self.out)

    def test_brief_mismatch(self):
        prepare(self.spec, self.out)
        self.mark_received()
        (self.out/"Kimi.md").write_text("changed",encoding="utf-8")
        self.assertFalse(audit(self.spec, self.out)["complete"])

    def test_changed_data_or_template(self):
        prepare(self.spec, self.out, blind=True)
        with self.assertRaises(ValueError):
            audit(self.spec, self.out, template=True)
        self.spec["slides"][4]["chart"]["series"][0][0] = 0.31
        with self.assertRaises(ValueError):
            audit(self.spec, self.out)

    def test_missing_designer_in_both_records(self):
        prepare(self.spec, self.out, blind=True)
        self.mark_received()
        for name in ("manifest.json","decisions.json"):
            f = self.out/name
            doc = load(f)
            del doc.get("briefs",doc)["Gemini"]
            f.write_text(json.dumps(doc),encoding="utf-8")
        with self.assertRaises(ValueError):
            audit(self.spec, self.out)

    def test_unused_designers_and_host_work(self):
        self.spec["slides"] = self.spec["slides"][:2]
        self.spec["slides"][0]["layout"] = "risk"
        result = prepare(self.spec,self.out)
        self.assertEqual(result["roles"], ["DeepSeek"])
        self.assertEqual(result["host_pages"], [1])

    def test_ballot_is_anonymous_and_incomplete_votes_stay_open(self):
        data = tally(self.spec, "ACACBBBBA")
        self.assertEqual(data["counts"], {"A":3,"B":4,"C":2})
        for role in DESIGNERS:
            self.assertNotIn(role, json.dumps(data))
        self.assertEqual(tally(self.spec, "ACACBBBB-")["unselected"],[9])
        for bad in ["ABC","ACACBBBBD","ACACBBBBAA"]:
            with self.assertRaises(ValueError):
                tally(self.spec, bad)

    def test_bad_input_leaves_no_packet(self):
        self.spec["slides"][4]["chart"]["series"] = [[True]]
        with self.assertRaises(ValueError):
            prepare(self.spec,self.out)
        self.assertFalse(self.out.exists())

    def test_unknown_profile(self):
        self.spec["profile"] = "unifed"
        with self.assertRaises(ValueError):
            plan(self.spec)
