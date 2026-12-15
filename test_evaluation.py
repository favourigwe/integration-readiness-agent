import unittest
from unittest.mock import Mock
from evaluate import CASES, Replay, run, score


class EvaluationTests(unittest.TestCase):
    def setUp(self):
        self.case = CASES[0]
        self.result = run(self.case, Replay(self.case))["result"]

    def test_all_contracts(self):
        self.assertEqual(len({c["id"] for c in CASES}), 24)
        for c in CASES:
            with self.subTest(case=c["id"]):
                self.assertTrue(run(c, Replay(c))["passed"])

    def test_wrong_but_real_citation(self):
        self.result["findings"]["Authentication"].update(source_ids=[5], evidence=self.case["passages"][4])
        report = score(self.case, self.result)
        self.assertFalse(report["passed"])
        self.assertEqual(sum(c["evidence_ok"] for c in report["checks"]), 6)

    def test_fabricated_text(self):
        self.result["findings"]["Limits"]["evidence"] = "500 requests per minute"
        self.assertFalse(score(self.case, self.result)["passed"])

    def test_wrong_status_same_counts(self):
        for area, status in [("Delivery","Confirmed"),("Testing","Partial")]:
            self.result["findings"][area]["status"] = status
        self.assertEqual(sum(x["status_ok"] for x in score(self.case, self.result)["checks"]), 5)

    def test_wrong_stage(self):
        self.result["stage"] = "Discovery needed"
        self.assertFalse(score(self.case, self.result)["passed"])

    def test_conflicting_sources(self):
        c = CASES[16]
        result = run(c, Replay(c))["result"]
        result["findings"]["Authentication"].update(source_ids=[2], evidence=c["passages"][1])
        self.assertFalse(score(c, result)["passed"])

    def test_no_silent_api_failure(self):
        client = Mock()
        client.responses.create.side_effect = RuntimeError("secret")
        result = run(self.case, client)
        self.assertFalse(result["passed"])
        self.assertNotIn("secret", str(result))
