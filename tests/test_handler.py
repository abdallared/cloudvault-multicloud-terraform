"""Unit tests for CloudVault AWS Lambda backend."""

import json
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "aws-app"))
os.environ["APP_SECRET"] = "unit-test-secret-key"

import handler  # noqa: E402


class TestCloudVaultHandler(unittest.TestCase):
    def test_password_hashing_and_verification(self):
        hashed = handler.hash_password("SecurePass123!")
        self.assertIn("$", hashed)
        self.assertTrue(handler.verify_password("SecurePass123!", hashed))
        self.assertFalse(handler.verify_password("WrongPassword", hashed))

    def test_token_creation_and_verification(self):
        token = handler.create_token("abdallah", ttl_seconds=60)
        self.assertEqual(handler.verify_token(token), "abdallah")
        self.assertIsNone(handler.verify_token(token + "tampered"))

    def test_expired_token_rejected(self):
        token = handler.create_token("abdallah", ttl_seconds=-10)
        self.assertIsNone(handler.verify_token(token))

    def test_health_endpoint(self):
        event = {"requestContext": {"http": {"method": "GET"}}, "rawPath": "/health"}
        res = handler.lambda_handler(event, None)
        self.assertEqual(res["statusCode"], 200)
        body = json.loads(res["body"])
        self.assertEqual(body["status"], "healthy")
        self.assertEqual(body["cloud"], "AWS")

    def test_benchmark_endpoint(self):
        event = {
            "requestContext": {"http": {"method": "GET"}},
            "rawPath": "/api/benchmark",
            "queryStringParameters": {"iterations": "2000"},
        }
        res = handler.lambda_handler(event, None)
        self.assertEqual(res["statusCode"], 200)
        body = json.loads(res["body"])
        self.assertEqual(body["status"], "success")
        self.assertEqual(body["iterations"], 2000)

    def test_protected_route_requires_auth(self):
        event = {"requestContext": {"http": {"method": "GET"}}, "rawPath": "/api/notes"}
        res = handler.lambda_handler(event, None)
        self.assertEqual(res["statusCode"], 401)

    def test_ui_renders_html(self):
        event = {"requestContext": {"http": {"method": "GET"}}, "rawPath": "/"}
        res = handler.lambda_handler(event, None)
        self.assertEqual(res["statusCode"], 200)
        self.assertIn("CloudVault", res["body"])


if __name__ == "__main__":
    unittest.main()
