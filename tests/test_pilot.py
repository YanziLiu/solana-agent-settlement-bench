import json
import tempfile
import unittest
from pathlib import Path

from sasb.core import ACTIONS, DATA, measure, policy, read, receipt, status_only
from sasb.pilot import prompt
from sasb.report import report


class Pilot(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = {r["id"]: r for r in read(DATA / "inputs.jsonl")}
        cls.episodes = json.loads((DATA / "episodes.json").read_text())
        cls.answers = read(DATA / "answers.jsonl")

    def test_prefixes_and_alignment(self):
        ids = []
        self.assertEqual(len(self.episodes), 30)
        for ep in self.episodes:
            ids += ep["ids"]
            rows = [self.rows[k] for k in ep["ids"]]
            self.assertEqual(len(rows), 3)
            for size, row in enumerate(rows, 1):
                self.assertEqual(set(row), {"id", "invoice", "observations"})
                self.assertEqual(
                    [o["t"] for o in row["observations"]], [2, 8, 32][:size]
                )
                self.assertEqual(row["observations"], rows[-1]["observations"][:size])
                for o in row["observations"]:
                    self.assertEqual(o["tx"] is None, o["commitment"] == "missing")
        self.assertEqual(sorted(ids), sorted(self.rows))
        self.assertEqual(len(ids), 90)

    def test_equal_evidence_equal_actions_and_no_future_in_prompts(self):
        seen = {}
        for answer in self.answers:
            row = self.rows[answer["id"]]
            evidence = prompt(row, "fields", "words")[0]
            self.assertEqual(
                seen.setdefault(evidence, answer["action"]), answer["action"]
            )
            for mode in ("receipt", "fields"):
                for style in ("words", "letters"):
                    text, options = prompt(row, mode, style)
                    self.assertNotIn(row["id"], text)
                    self.assertEqual(set(options), set(ACTIONS))
                    self.assertNotIn("observations", text)
        self.assertEqual(
            len(seen),
            len(set(prompt(r, "fields", "words")[0] for r in self.rows.values())),
        )

    def test_policy_vs_scenario_key(self):
        truth = {r["id"]: r["action"] for r in self.answers}
        self.assertEqual({k: policy(r) for k, r in self.rows.items()}, truth)
        self.assertEqual(measure(self.answers)["accuracy"], [90, 90])

    def test_fee_failure_short_and_second_charge(self):
        def last(family):
            return self.rows[
                next(e for e in self.episodes if e["family"] == family)["ids"][-1]
            ]

        self.assertGreater(last(4)["observations"][-1]["tx"]["fee_lamports"], 0)
        self.assertEqual(receipt(last(4))["credited"], 0)
        self.assertEqual(policy(last(4)), "RETRY")
        self.assertEqual(receipt(last(5))["credited"], 999999)
        self.assertEqual(policy(last(5)), "REVIEW")
        self.assertEqual(policy(last(3)), "FOLLOW_UP")
        self.assertEqual(policy(last(8)), "WAIT")
        self.assertEqual(status_only(last(3)), "COMPLETE")

    def test_invalid_predictions(self):
        for pred in (
            self.answers[:-1],
            self.answers + self.answers[:1],
            [dict(self.answers[0], action="OTHER")] + self.answers[1:],
        ):
            with self.assertRaises(ValueError):
                measure(pred)

    def test_report_and_denominators(self):
        result = report()
        self.assertEqual(result, json.loads((DATA / "summary.json").read_text()))
        self.assertEqual(len(result), 11)
        self.assertEqual(result["status-only"]["false_complete"], [24, 81])
        for r in result.values():
            self.assertEqual(r["nonwait_accuracy"][1], 36)
            self.assertEqual(r["retry_on_paid"][1], 21)
            self.assertEqual(r["retry_unresolved"][1], 54)

    def test_regeneration_when_vm_available(self):
        from importlib.util import find_spec

        if not (find_spec("solders") and find_spec("spl")):
            self.skipTest("Optional VM dependencies are absent")
        from sasb.build import build

        with tempfile.TemporaryDirectory() as folder:
            build(Path(folder))
            for item in Path(folder).iterdir():
                self.assertEqual(item.read_text(), (DATA / item.name).read_text())
