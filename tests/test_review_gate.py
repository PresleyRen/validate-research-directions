import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from scripts.review_gate import DIMENSIONS, check_freeze, review

ROOT = Path(__file__).resolve().parents[1]


def example(stage="protocol"):
    record = json.loads((ROOT / "tests/screen-example.json").read_text())
    record["stage"] = stage
    record["protocol"] = {field: "Fixture protocol value" for field in (
        "question", "audience", "budget", "anchor", "endpoint", "comparator",
        "unit", "threshold", "exclusions", "stop_rule", "quality_gate")}
    record["dimensions"]["D12"]["evidence"].append(
        {"kind": "artifact", "anchor": record["protocol"]["anchor"], "finding": "Inspected fixture protocol"})
    return record


def repair(feasible=True):
    if not feasible:
        return {"feasible": False, "reason": "The identified dependency is outside the budget",
                "next_action": "Pre-screen the smaller candidate using the same input"}
    return {"feasible": True, "reason": "A small comparison can answer the decision question",
            "cost": "One local run", "success_check": "Match the logged total", "stop_rule": "At one hour",
            "next_action": "Execute the comparison on the existing input fixture"}


class ReviewGateTests(unittest.TestCase):
    def test_screen_pass_is_distinct_from_approval(self):
        self.assertEqual(review(example("screen"))["decision"], "pre_screened")
        self.assertEqual(review(example())["decision"], "approve")

    def test_complete_prescreen_required(self):
        record = example("screen")
        del record["dimensions"]["D14"]
        with self.assertRaisesRegex(ValueError, "every core dimension"):
            review(record)

    def test_no_opt_out(self):
        record = example()
        record["dimensions"]["D08"]["required"] = False
        with self.assertRaisesRegex(ValueError, "every dimension is mandatory"):
            review(record)

    def test_only_plans_cannot_pass(self):
        for stage in ("screen", "protocol"):
            record = example(stage)
            for row in record["dimensions"].values():
                for item in row["evidence"]:
                    item["kind"] = "plan"
            with self.subTest(stage=stage), self.assertRaisesRegex(ValueError, "beyond a plan"):
                review(record)

    def test_feasibility_requires_checked_material(self):
        for dimension in ("D06", "D11", "D12", "D15"):
            record = example()
            for item in record["dimensions"][dimension]["evidence"]:
                item["kind"] = "analysis"
            with self.subTest(dimension=dimension), self.assertRaisesRegex(ValueError, f"{dimension}: pass requires"):
                review(record)

    def test_partial_pass_blocks_and_returns_bounded_repair(self):
        record = example()
        record["dimensions"]["D09"].update(status="partial", repair=repair())
        result = review(record)
        self.assertEqual((result["decision"], result["passed_count"]), ("repair", len(DIMENSIONS) - 1))
        self.assertEqual(result["blockers"][0]["repair"]["stop_rule"], "At one hour")

    def test_failure_with_feasible_repair_stays_in_repair(self):
        record = example()
        record["dimensions"]["D09"].update(status="fail", repair=repair())
        self.assertEqual(review(record)["decision"], "repair")

    def test_unfixable_blocker_pivots_but_retains_all_blockers(self):
        record = example()
        record["dimensions"]["D09"].update(status="fail", repair=repair(False))
        record["dimensions"]["D11"].update(status="partial", repair=repair())
        result = review(record)
        self.assertEqual(result["decision"], "pivot")
        self.assertEqual([x["dimension"] for x in result["blockers"]], ["D09", "D11"])
        self.assertTrue(result["blockers"][0]["repair"]["next_action"])

    def test_all_missing_evidence_still_routes_to_a_next_action(self):
        record = example()
        for key in DIMENSIONS:
            record["dimensions"][key].update(status="insufficient", evidence=[], repair=repair())
        result = review(record)
        self.assertEqual((result["decision"], result["passed_count"]), ("repair", 0))
        self.assertEqual(len(result["blockers"]), len(DIMENSIONS))

    def test_feasible_repair_requires_stop_rule(self):
        record = example()
        item = repair()
        del item["stop_rule"]
        record["dimensions"]["D11"].update(status="insufficient", repair=item)
        with self.assertRaisesRegex(ValueError, "repair.stop_rule"):
            review(record)

    def test_formal_pass_requires_frozen_protocol(self):
        record = example()
        del record["protocol"]["threshold"]
        with self.assertRaisesRegex(ValueError, "protocol.threshold"):
            review(record)

    def test_formal_pass_links_frozen_protocol(self):
        record = example()
        record["protocol"]["anchor"] = "Different protocol"
        with self.assertRaisesRegex(ValueError, "inspected frozen protocol"):
            review(record)

    def test_checked_reader_feedback_supports_positioning(self):
        record = example()
        record["dimensions"]["D14"]["evidence"] = [{
            "kind": "observation", "anchor": "Reviewed reader interview notes",
            "finding": "Audience identified a concrete use for the finding",
        }]
        self.assertEqual(review(record)["decision"], "approve")

    def test_missing_quality_gate_blocks_protocol(self):
        record = example()
        del record["protocol"]["quality_gate"]
        with self.assertRaisesRegex(ValueError, "protocol.quality_gate"):
            review(record)

    def test_condition_screening_cannot_be_skipped(self):
        record = example()
        del record["conditions"]["C04"]
        with self.assertRaisesRegex(ValueError, "every conditional"):
            review(record)

    def test_known_nonapplicability_does_not_block(self):
        result = review(example())
        self.assertEqual((result["decision"], result["required_count"]), ("approve", len(DIMENSIONS)))

    def test_nonapplicability_needs_a_reason(self):
        record = example()
        record["conditions"]["C01"]["reason"] = ""
        with self.assertRaisesRegex(ValueError, "document applicability"):
            review(record)

    def test_triggered_condition_is_mandatory(self):
        record = example()
        record["conditions"]["C02"] = {
            "applicability": "applicable", "reason": "Proprietary records",
            "criterion": "Confirm permission and an audit path", "status": "insufficient",
            "repair": repair(),
        }
        result = review(record)
        self.assertEqual((result["decision"], result["required_count"]), ("repair", len(DIMENSIONS) + 1))
        self.assertEqual(result["blockers"][0]["dimension"], "C02")
        record["conditions"]["C02"].update(status="pass", evidence=[{
            "kind": "artifact", "anchor": "Agreement and access-check receipt",
            "finding": "Approved purpose and working access"}])
        self.assertEqual(review(record)["decision"], "approve")

    def test_unknown_applicability_cannot_pass(self):
        record = example()
        record["conditions"]["C03"] = {
            "applicability": "undetermined", "reason": "Deployment context unknown",
            "criterion": "Check risk to affected parties", "status": "pass"}
        with self.assertRaisesRegex(ValueError, "undetermined applicability blocks"):
            review(record)
        record["conditions"]["C03"].update(status="insufficient", repair=repair())
        self.assertEqual(review(record)["decision"], "repair")

    def test_omitted_conditions_have_explicit_reasons(self):
        record = example()
        record["conditions"]["C03"] = {
            "applicability": "undetermined", "reason": "Unknown use case",
            "criterion": "Check context", "status": "insufficient", "repair": repair()}
        verdict = review(record)
        self.assertEqual(verdict["required_count"], 16)
        self.assertEqual(set(verdict["not_applicable"]), {"C01", "C02", "C04", "C05"})
        self.assertEqual(verdict["not_applicable"]["C01"], record["conditions"]["C01"]["reason"])

    def test_cli_rejects_overwritten_verdict(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "review.json"
            data = json.dumps(example()).replace('"status": "pass"', '"status":"fail","status":"pass"', 1)
            path.write_text(data, encoding="utf-8-sig")
            result = subprocess.run([sys.executable, str(ROOT / "scripts/review_gate.py"), str(path)],
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)
            self.assertIn("duplicate JSON key: status", result.stderr)
            self.assertEqual(result.stdout, "")

    def test_freeze_binds_protocol_inputs_and_receipt(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            record = example()
            record["protocol"]["anchor"] = "plan.md"
            record["dimensions"]["D12"]["evidence"][-1]["anchor"] = "plan.md"
            raw = b"fixed"
            digest = hashlib.sha256(raw).hexdigest()
            for name in ("plan.md", "input 1.csv"):
                (root / name).write_bytes(raw)
            manifest = root / "freeze.sha256"
            manifest.write_text(f"{digest}  plan.md\n{digest} *input 1.csv\n")
            expected = hashlib.sha256(manifest.read_bytes()).hexdigest()
            result = check_freeze(record, root, manifest.name, expected)
            self.assertEqual(result["checked_files"], 2)
            self.assertTrue(result["manifest_pinned"])
            (root / "input 1.csv").write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "Frozen hash mismatch"):
                check_freeze(record, root, manifest.name)
            manifest.write_text(f"{digest}  plan.md\n")
            with self.assertRaisesRegex(ValueError, "manifest hash mismatch"):
                check_freeze(record, root, manifest.name, expected)
            for name in ["../plan.md", "/plan.md", "missing", "plan.md\n" + digest + "  ./plan.md"]:
                manifest.write_text(f"{digest}  {name}\n")
                with self.subTest(name=name), self.assertRaises(ValueError):
                    check_freeze(record, root, manifest.name)
            manifest.write_text(f"{digest}  input 1.csv\n")
            with self.assertRaisesRegex(ValueError, "D12 protocol missing"):
                check_freeze(record, root, manifest.name)

    def test_freeze_rejects_unpaired_options_and_links(self):
        script = ROOT / "scripts/review_gate.py"
        sample = ROOT / "tests/screen-example.json"
        for option in ["--root", "--freeze", "--freeze-sha256"]:
            result = subprocess.run([sys.executable, str(script), str(sample), option, "example"],
                                    text=True, capture_output=True)
            self.assertEqual(result.returncode, 2)
            self.assertIn("Use --root and --freeze together", result.stderr)
            self.assertEqual(result.stdout, "")
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            with self.assertRaisesRegex(ValueError, "protocol record"):
                check_freeze(example("screen"), root, "manifest")
            (root / "plan").write_bytes(b"")
            (root / "alias").symlink_to("plan")
            (root / "manifest").write_text(hashlib.sha256(b"").hexdigest() + "  alias\n")
            with self.assertRaisesRegex(ValueError, "symlink"):
                check_freeze(example(), root, "manifest")

    def test_cli_approve_blocked_invalid(self):
        blocked = example()
        blocked["dimensions"]["D02"].update(status="insufficient", evidence=[], repair=repair())
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "review.json"
            for record, expected_exit in [(example(), 0), (blocked, 1), ({}, 2)]:
                path.write_text(json.dumps(record))
                result = subprocess.run([sys.executable, str(ROOT / "scripts/review_gate.py"), str(path)],
                                        capture_output=True, text=True)
                self.assertEqual(result.returncode, expected_exit, result.stderr)
