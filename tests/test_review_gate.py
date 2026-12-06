import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from scripts.review_gate import DIMENSIONS, review

ROOT = Path(__file__).resolve().parents[1]


def example(stage="screen"):
    record = json.loads((ROOT / "tests/screen-example.json").read_text())
    record["stage"] = stage
    return record


def reviewed(stage="evidence"):
    record = example(stage)
    record["venue"] = "Fixture Venue"
    record["dimensions"] = {
        key: {"required": True, "status": "pass", "criterion": "Fixture threshold",
              "evidence": [{"kind": "observation", "anchor": "Fixture results", "finding": "Observed value"}]}
        for key in DIMENSIONS
    }
    return record


class ReviewGateTests(unittest.TestCase):
    def test_example_passes_screen(self):
        self.assertEqual(review(example())["required_count"], 4)
        self.assertEqual(review(example())["decision"], "proceed")

    def test_cannot_skip_later_mandatory_dimensions(self):
        with self.assertRaisesRegex(ValueError, "D04: compulsory"):
            review(example("protocol"))

    def test_missing_main_evidence_blocks_even_with_13_other_passes(self):
        record = reviewed()
        record["dimensions"]["D09"].update(status="insufficient", evidence=[], next_action="Obtain outcome data")
        result = review(record)
        self.assertEqual(result["decision"], "gather_evidence")
        self.assertEqual([item["dimension"] for item in result["blockers"]], ["D09"])

    def test_observed_failure_requires_revision_with_all_other_passes(self):
        record = reviewed()
        record["dimensions"]["D09"].update(status="fail", next_action="Remove unsupported speed claim")
        self.assertEqual(review(record)["decision"], "revise_or_pivot")

    def test_plan_cannot_pass_evidence(self):
        record = reviewed()
        record["dimensions"]["D09"]["evidence"][0]["kind"] = "plan"
        with self.assertRaisesRegex(ValueError, "plan alone"):
            review(record)

    def test_citation_alone_not_main_result(self):
        record = reviewed()
        record["dimensions"]["D09"]["evidence"][0]["kind"] = "primary_source"
        with self.assertRaisesRegex(ValueError, "substantive results"):
            review(record)

    def test_theory_can_pass_with_proof_and_requires_proof_audit(self):
        record = reviewed()
        record["claim_types"] = ["theoretical"]
        for key in ("D08", "D09"):
            record["dimensions"][key]["evidence"][0]["kind"] = "proof"
        self.assertEqual(review(record)["decision"], "proceed")
        record["dimensions"]["D08"]["required"] = False
        with self.assertRaisesRegex(ValueError, "D08: compulsory"):
            review(record)

    def test_stage_requires_venue_for_submission(self):
        record = reviewed("submission")
        record.pop("venue")
        with self.assertRaisesRegex(ValueError, "named venue"):
            review(record)

    def test_nonapplicability_needs_a_reason(self):
        record = example()
        record["dimensions"]["D08"]["status"] = "not_applicable"
        with self.assertRaisesRegex(ValueError, "needs a reason"):
            review(record)
        record["dimensions"]["D08"]["reason"] = "Mechanistic claim is outside this screen"
        self.assertEqual(review(record)["decision"], "proceed")

    def test_cli_proceed_block_and_invalid(self):
        good = example()
        blocked = example()
        blocked["dimensions"]["D02"].update(status="insufficient", next_action="Check nearby paper")
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "review.json"
            for record, expected_exit in [(good, 0), (blocked, 1), ({}, 2)]:
                path.write_text(json.dumps(record))
                result = subprocess.run([sys.executable, str(ROOT / "scripts/review_gate.py"), str(path)],
                                        capture_output=True, text=True)
                self.assertEqual(result.returncode, expected_exit, result.stderr)
