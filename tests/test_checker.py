import json
from pathlib import Path
import subprocess
import sys
import unittest

from checker import check_answer

ROOT = Path(__file__).resolve().parents[1]


class CheckerTests(unittest.TestCase):
    def test_original_cases(self):
        cases = json.loads((ROOT / "examples/cases.json").read_text(encoding="utf-8"))
        self.assertEqual(len(cases), 3)
        for case in cases:
            with self.subTest(case=case["name"]):
                result = check_answer(case["reference"], case["answer"])
                expected = case["expected_claim_verdicts"]
                self.assertEqual([c["verdict"] for c in result["claims"]], expected)
                self.assertEqual(result["overall_verdict"], case["expected_overall_verdict"])
                self.assertEqual(result["summary"]["total_claims"], len(expected))
                self.assertEqual(result["summary"]["supported"], expected.count("SUPPORTED"))
                self.assertEqual(result["summary"]["unsupported"], expected.count("UNSUPPORTED"))
                self.assertEqual(result["summary"]["support_percentage"],
                                 round(expected.count("SUPPORTED") / len(expected) * 100, 2))
                for claim in result["claims"]:
                    if claim["verdict"] == "SUPPORTED":
                        self.assertIn(claim["evidence"], case["reference"])
                    else:
                        self.assertIsNone(claim["evidence"])

    def test_dangerous_false_positives(self):
        pairs = [
            ("Refunds take 7 days.", "Refunds take 70 days."),
            ("Customers are not eligible for refunds.", "Customers are eligible for refunds."),
            ("Returns are allowed only if unused.", "Returns are allowed."),
            ("Refunds take 7 business days.", "Refunds take 7 calendar days."),
            ("Shipping costs $5.", "Shipping costs $50."),
            ("Customers pay merchants.", "Merchants pay customers."),
            ("Returns are free.", "Returns are free and replacements are free."),
            ("Refunds take at least 7 days.", "Refunds take at most 7 days."),
            ("Returns are allowed; opened items are excluded.", "Returns are allowed."),
            ("Shipping is free?", "Shipping is free."),
        ]
        for reference, answer in pairs:
            with self.subTest(answer=answer):
                result = check_answer(reference, answer)
                self.assertEqual(result["overall_verdict"], "UNSUPPORTED")
                expected = "CONTRADICTED" if "not eligible" in reference else "UNSUPPORTED"
                self.assertEqual(result["claims"][0]["verdict"], expected)
                self.assertEqual(result["claims"][0]["evidence"],
                                 reference if expected == "CONTRADICTED" else None)

    def test_bullets_mixed_claims_and_original_evidence(self):
        reference = "Delivery takes 3 days. Refunds aren't available."
        result = check_answer(reference, "- delivery takes 3 days!\n* Refunds are not available.\n3. Gifts are free.")
        self.assertEqual([c["verdict"] for c in result["claims"]],
                         ["SUPPORTED", "SUPPORTED", "UNSUPPORTED"])
        self.assertEqual(result["claims"][1]["evidence"], "Refunds aren't available.")
        self.assertEqual([c["id"] for c in result["claims"]], [1, 2, 3])

    def test_decimal_and_unknown_claim_retained(self):
        result = check_answer("Shipping costs $4.50.", "Shipping costs $4.50. Perhaps magic?")
        self.assertEqual(len(result["claims"]), 2)
        self.assertEqual(result["claims"][0]["verdict"], "SUPPORTED")
        self.assertEqual(result["claims"][1]["claim"], "Perhaps magic?")

    def test_invalid_inputs(self):
        for invalid in ("", " \n ", "...", "- ", "1. "):
            for args in ((invalid, "A policy."), ("A policy.", invalid)):
                with self.subTest(args=args), self.assertRaises(ValueError):
                    check_answer(*args)
        for invalid in (None, 42, []):
            for args in ((invalid, "A policy."), ("A policy.", invalid)):
                with self.subTest(args=args), self.assertRaises(TypeError):
                    check_answer(*args)

    def test_cli_json_and_errors(self):
        result = subprocess.run([sys.executable, str(ROOT / "main.py"), "--demo", "--json"],
                                capture_output=True, text=True, cwd=ROOT.parent)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len(json.loads(result.stdout)), 6)
        for args in ([], ["--reference", "missing", "--answer", "missing"],
                     ["--demo", "--answer", "missing"]):
            result = subprocess.run([sys.executable, str(ROOT / "main.py"), *args],
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)
            self.assertIn("error:", result.stderr)
            self.assertNotIn("Traceback", result.stderr)

    def test_stretch_cases(self):
        cases = json.loads((ROOT / "examples/stretch_cases.json").read_text(encoding="utf-8"))
        for case in cases:
            with self.subTest(case=case["name"]):
                result = check_answer(case["reference"], case["answer"], case.get("required_facts"))
                self.assertEqual([c["verdict"] for c in result["claims"]], case["expected_claim_verdicts"])
                self.assertEqual(result["overall_verdict"], case["expected_overall_verdict"])
                self.assertEqual(result.get("missing_required_facts", []),
                                 case.get("expected_missing_required_facts", []))

    def test_contradictions_are_narrow_and_bidirectional(self):
        for reference, answer in [("Shipping is not free.", "Shipping is free."),
                                  ("Refunds are available.", "Refunds aren't available.")]:
            result = check_answer(reference, answer)
            self.assertEqual(result["claims"][0]["verdict"], "CONTRADICTED")
            self.assertEqual(result["claims"][0]["evidence"], reference)
            self.assertEqual(result["summary"]["contradicted"], 1)
            self.assertEqual(result["summary"]["unsupported"], 0)
        for reference, answer in [
            ("Shipping is not only free.", "Shipping is only free."),
            ("Shipping is not free if expedited.", "Shipping is free if expedited."),
            ("Refunds take within 7 days.", "Refunds take within 70 days."),
            ("Shipping is free?", "Shipping is not free."),
        ]:
            self.assertEqual(check_answer(reference, answer)["claims"][0]["verdict"], "UNSUPPORTED")
        conflict = check_answer("Shipping is free. Shipping is not free.", "Shipping is free.")
        self.assertEqual(conflict["claims"][0]["verdict"], "UNSUPPORTED")

    def test_required_facts_coverage_and_validation(self):
        reference = "Refunds are not available. Shipping is free."
        result = check_answer(reference, "Refunds aren't available.",
                              ["Refunds are not available.", "Shipping is free."])
        self.assertEqual([c["covered"] for c in result["required_fact_checks"]], [True, False])
        self.assertEqual(result["missing_required_facts"], ["Shipping is free."])
        self.assertEqual(result["overall_verdict"], "FULLY_SUPPORTED")
        wrong = check_answer(reference, "Shipping is not free.", ["Shipping is free."])
        self.assertEqual(wrong["required_fact_checks"][0]["answer_verdict"], "CONTRADICTED")
        self.assertEqual(wrong["missing_required_facts"], ["Shipping is free."])
        self.assertNotIn("missing_required_facts", check_answer(reference, reference))
        self.assertEqual(check_answer(reference, reference, [])["missing_required_facts"], [])
        for facts, error in [("Shipping is free.", TypeError), ([None], TypeError),
                             ([""], ValueError), (["Unknown policy."], ValueError),
                             ([reference], ValueError)]:
            with self.subTest(facts=facts), self.assertRaises(error):
                check_answer(reference, reference, facts)

    def test_required_facts_cli(self):
        result = subprocess.run([sys.executable, str(ROOT / "main.py"),
                                 "--reference", str(ROOT / "examples/reference.txt"),
                                 "--answer", str(ROOT / "examples/answer.txt"),
                                 "--required-facts", str(ROOT / "examples/required_facts.txt"), "--json"],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["missing_required_facts"],
                         ["Tracking is available after dispatch."])


if __name__ == "__main__":
    unittest.main()
