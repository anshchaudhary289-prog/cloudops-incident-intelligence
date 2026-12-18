"""Run: python -m unittest test_incident -v   (stdlib only)"""
import json
import unittest

from incident import explain
from lambda_handler import lambda_handler


class TestExplain(unittest.TestCase):
    def test_503_is_critical_with_fix(self):
        r = explain("Shop site", "https://shop.example", status_code=503)
        self.assertEqual(r["severity"], "critical")
        self.assertIn("503", r["title"])
        self.assertIn("First fix", r["message"])

    def test_timeout(self):
        r = explain("API", "https://api.example", error="The operation timed out")
        self.assertIn("timeout", r["title"].lower())

    def test_dns(self):
        r = explain("Site", "https://x.example",
                    error="[Errno -2] Name or service not known")
        self.assertIn("DNS", r["title"])

    def test_connection_refused(self):
        r = explain("Site", "http://x.example", error="[Errno 111] Connection refused")
        self.assertIn("refused", r["title"].lower())

    def test_404_is_warning(self):
        r = explain("Site", "https://x.example/gone", status_code=404)
        self.assertEqual(r["severity"], "warning")

    def test_unknown_still_answers(self):
        r = explain("Site", "https://x.example", error="weird failure")
        self.assertIn("weird failure", r["message"])


class TestLambda(unittest.TestCase):
    def test_direct_payload(self):
        out = lambda_handler({"name": "Shop", "url": "https://s.example",
                              "status_code": 500})
        body = json.loads(out["body"])
        self.assertIn("Shop is DOWN", body["message"])

    def test_cloudwatch_alarm_via_sns(self):
        alarm = {"AlarmName": "shop-down",
                 "AlarmDescription": "url=https://s.example status=503",
                 "NewStateReason": "Threshold crossed"}
        event = {"Records": [{"Sns": {"Message": json.dumps(alarm)}}]}
        body = json.loads(lambda_handler(event)["body"])
        self.assertIn("503", body["title"])
        self.assertIn("https://s.example", body["message"])


if __name__ == "__main__":
    unittest.main()
