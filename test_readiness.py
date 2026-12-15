import json
import unittest
from unittest.mock import Mock, patch
from streamlit.testing.v1 import AppTest
from readiness import analyze, assess, sample


class ReviewTests(unittest.TestCase):
    def test_stages(self):
        for name, count, stage in [
            ("Scheduling", 0, "Discovery needed"),
            ("Commerce", 2, "Ready for technical planning"),
            ("Logistics", 7, "Ready for implementation planning")
        ]:
            result = assess(*sample(name)[2:])
            self.assertEqual((result["confirmed"], result["stage"]), (count, stage))

    def test_unverified(self):
        source, rows = sample("Logistics")[2:]
        for quote in [" ", "Invented credential"]:
            rows["Authentication"]["evidence"] = quote
            result = assess(source, rows)
            self.assertEqual(result["blockers"], ["Authentication"])
            self.assertEqual(result["findings"]["Authentication"]["evidence"], "")

    def test_invalid(self):
        source, rows = sample("Commerce")[2:]
        rows["API"]["status"] = "Maybe"
        with self.assertRaises(ValueError):
            assess(source, rows)
        del rows["API"]
        with self.assertRaises(ValueError):
            assess(source, rows)

    def test_mock_api(self):
        client = Mock()
        partner, goal, source, rows = sample("Commerce")
        client.responses.create.return_value.output_text = json.dumps({k: dict(v, source_ids=[i]) for i,(k,v) in enumerate(rows.items(),1)})
        self.assertEqual(analyze(client, partner, goal, source)["confirmed"], 2)

    def test_comparison(self):
        app = AppTest.from_file("app.py").run()
        app.button[0].click().run()
        app.radio[0].set_value("Logistics").run()
        app.button[0].click().run()
        self.assertEqual(len(app.dataframe[0].value), 2)
        app.button[-1].click().run()
        self.assertFalse(app.dataframe)
        self.assertFalse(app.exception)

    @patch("openai.OpenAI")
    def test_public_demo(self, client):
        for flag, address in [("0", None), ("0", "127.0.0.1"), ("1", "0.0.0.0")]:
            with self.subTest(flag=flag, address=address), patch.dict(
                "os.environ", OPENAI_API_KEY="mock", ENABLE_LOCAL_REVIEWS=flag
            ), patch("streamlit.get_option", return_value=address):
                app = AppTest.from_file("app.py").run()
                self.assertFalse(app.exception)
                self.assertEqual(app.radio[0].options, ["Commerce", "Logistics", "Scheduling"])
                self.assertFalse(app.text_area)
        client.assert_not_called()

    @patch.dict("os.environ", OPENAI_API_KEY="mock", ENABLE_LOCAL_REVIEWS="1")
    @patch("streamlit.get_option", return_value="127.0.0.1")
    @patch("openai.OpenAI")
    def test_custom(self, client, config):
        app = AppTest.from_file("app.py").run()
        app.radio[0].set_value("Custom review").run()
        app.button[0].click().run()
        self.assertTrue(app.warning)
        partner, goal, source, rows = sample("Commerce")
        client.return_value.responses.create.return_value.output_text = json.dumps({k: dict(v, source_ids=[i]) for i,(k,v) in enumerate(rows.items(),1)})
        app.text_input[0].set_value(partner)
        app.text_area[0].set_value(goal)
        app.text_area[1].set_value(source)
        app.button[0].click().run()
        self.assertEqual(app.session_state["latest"][1]["stage"], "Ready for technical planning")
        app.text_area[1].set_value("Changed").run()
        self.assertFalse(app.tabs)
        self.assertFalse(app.exception)

    def test_payflow(self):
        source, rows = sample("Logistics")[2:]
        note = "Webhook notifications are supported for successful payments and completed refunds."
        rows["Delivery"]["evidence"] = note
        rows["Permissions"] = dict(status="Unknown", evidence="", action="Which scopes allow reading refunds?")
        checked = assess(source + note, rows)["findings"]
        self.assertEqual(checked["Delivery"]["status"], "Partial")
        self.assertIn("identifiers", checked["Delivery"]["action"])
        self.assertEqual(checked["Permissions"]["action"], "Which scopes allow reading refunds?")

    def test_named_event(self):
        source, rows = sample("Logistics")[2:]
        note = "Subscribe to shipment.updated."
        rows["Delivery"]["evidence"] = note
        self.assertEqual(assess(source + note, rows)["confirmed"], 7)

    def test_payflow_passages(self):
        source = """PayFlow provides a REST API that allows authorized applications to retrieve payment and refund information.

The GET /v1/payments endpoint returns payment records containing transaction IDs, payment amounts, currencies, timestamps, and payment statuses.

The GET /v1/refunds endpoint returns refund information associated with existing transactions.

Authentication is performed using OAuth 2.0 client credentials.

A sandbox environment is available for developers to test transactions using simulated payment data.

Webhook notifications are supported for successful payments and completed refunds.

API requests are subject to rate limits."""
        client = Mock()
        rows = {k: dict(status=status, source_ids=ids, action="") for k,status,ids in [
            ("API","Confirmed",[2,3]), ("Authentication","Confirmed",[4]),
            ("Permissions","Unknown",[]), ("Testing","Confirmed",[5]),
            ("Delivery","Confirmed",[6]), ("Data","Partial",[2,3]), ("Limits","Partial",[7])]}
        client.responses.create.return_value.output_text = json.dumps(rows)
        result = analyze(client, "PayFlow", "Sync payments and refunds", source)
        self.assertEqual(result["stage"], "Ready for technical planning")
        self.assertEqual(result["confirmed"], 3)
        self.assertEqual(result["findings"]["Delivery"]["status"], "Partial")
        self.assertEqual(result["findings"]["Authentication"]["evidence"], source.split("\n\n")[3])
        self.assertIn("/v1/refunds", result["findings"]["API"]["evidence"])
        for invalid in [[0], [8], [True], [], ["1"]]:
            rows["API"]["source_ids"] = invalid
            client.responses.create.return_value.output_text = json.dumps(rows)
            with self.assertRaises(ValueError):
                analyze(client, "PayFlow", "Sync", source)
