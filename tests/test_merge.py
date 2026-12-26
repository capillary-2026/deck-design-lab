"""Exercise combined plan rules and offline collaboration with fictional records."""
import json
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from check_story import check_plan
from review_round import check, init, load


class Combined(unittest.TestCase):
    def setUp(self):
        self.spec = load(ROOT / "examples/review_gate.json")
        self.slide = self.spec["slides"][0]
        self.slide["table"] = [["站点", "订单"], ["甲", "100"]]
        self.chart = self.slide["chart"]

    def test_gate_and_table(self):
        self.assertEqual(check_plan(self.spec), [])
        self.slide["table"][1].pop()
        self.assertTrue(check_plan(self.spec))

    def test_two_independent_errors(self):
        self.slide["title"] = self.chart["rate_gate"]["title_met"]
        self.slide["table"][1].pop()
        self.assertEqual(len(check_plan(self.spec)), 2)

    def test_empty_names_and_whitespace_variants(self):
        for names in [["甲", " "], ["甲", " 甲 "]]:
            self.chart["series_names"] = names
            self.assertTrue(check_plan(self.spec))

    def test_malformed_chart_does_not_run_decision(self):
        for bad in [[], [[1]], None, [[0.9, True], [0.8, 0.82]]]:
            self.chart["series"] = bad
            self.assertTrue(check_plan(self.spec))

    def test_fraction_beats_display_rounding(self):
        self.chart["rate_gate"]["counts"] = [[949, 1000], [96, 100]]
        self.chart["series"] = [[0.9, 0.949], [0.8, 0.96]]
        self.assertFalse(check_plan(self.spec))
        self.chart["series"][0][1] = 0.95
        self.assertTrue(check_plan(self.spec))


class ReviewRound(unittest.TestCase):
    def setUp(self):
        home = TemporaryDirectory()
        self.addCleanup(home.cleanup)
        self.dest = Path(home.name) / "round"
        self.plan = load(ROOT / "examples/review_round.json")
        self.plan["host_notes"] = "KEEP_HOST_LOCAL"
        self.plan["roles"]["editor"] = "FOR_EDITOR_ALONE"
        self.start = init(self.plan, self.dest)
        self.path = self.dest / "decisions.json"
        self.rows = load(self.path)

    def finished(self):
        for row in self.rows.values():
            row.update(status="accepted", reviewer="reviewer", response="solution",
                       reason="confirmed", retest="rechecked against data")

    def result(self):
        self.path.write_text(json.dumps(self.rows), encoding="utf-8")
        return check(self.dest)

    def test_no_implicit_completion(self):
        self.assertEqual(self.start["sent"], 0)
        result = check(self.dest)
        self.assertFalse(result["complete"])
        self.assertEqual(set(result["outstanding"]), set(self.plan["roles"]))

    def test_minimal_briefs(self):
        for role in self.rows:
            text = (self.dest / (role+".md")).read_text(encoding="utf-8")
            self.assertNotIn("KEEP_HOST_LOCAL", text)
            self.assertEqual("FOR_EDITOR_ALONE" in text, role == "editor")

    def test_existing_round_is_safe(self):
        self.finished()
        self.assertTrue(self.result()["complete"])
        with self.assertRaises(FileExistsError):
            init(self.plan, self.dest)
        self.assertEqual(load(self.path), self.rows)

    def test_revisions_and_missing_replies(self):
        self.finished()
        self.rows["editor"]["status"] = "revise"
        self.rows["visual"]["response"] = ""
        r = self.result()
        self.assertEqual(r["outstanding"], ["editor"])
        self.assertTrue(r["errors"])
        self.assertFalse(r["complete"])

    def test_partial_requires_retest(self):
        self.finished()
        self.rows["editor"].update(status="partial", retest="")
        self.assertFalse(self.result()["complete"])
        self.rows["editor"]["retest"]="updated and retested"
        self.assertTrue(self.result()["complete"])

    def test_deferred_is_not_finished(self):
        self.finished()
        self.rows["editor"] = {"status":"deferred", "reason":"not available"}
        info = self.result()
        self.assertEqual(info["deferred"], ["editor"])
        self.assertFalse(info["complete"])

    def test_changed_question_reopens_round(self):
        self.finished()
        self.assertTrue(self.result()["complete"])
        (self.dest/"evidence.md").write_text("Different question",encoding="utf-8")
        self.assertFalse(self.result()["complete"])

    def test_no_silent_role_removal(self):
        self.finished()
        del self.rows["editor"]
        with self.assertRaises(ValueError):
            self.result()

    def test_unknown_role_ignored_nowhere(self):
        self.plan["roles"] = {"unknown":"test"}
        with self.assertRaises(ValueError):
            init(self.plan, self.dest.parent/"second")


if __name__ == "__main__":
    unittest.main()
