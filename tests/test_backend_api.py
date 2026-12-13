import io
import json
import unittest
from unittest.mock import patch

from backend.server import application


def call(path, method="GET", payload=None, content_type="application/json"):
    captured = {}
    def start_response(status, headers):
        captured["status"] = status
        captured["headers"] = headers
    raw = b"" if payload is None else json.dumps(payload).encode("utf-8")
    environ = {
        "REQUEST_METHOD": method, "PATH_INFO": path,
        "CONTENT_TYPE": content_type, "CONTENT_LENGTH": str(len(raw)),
        "wsgi.input": io.BytesIO(raw)
    }
    body = b"".join(application(environ, start_response))
    return captured["status"], dict(captured["headers"]), body


class BackendApiTests(unittest.TestCase):
    def test_health_does_not_expose_secret(self):
        with patch.dict("os.environ", {"GEMINI_API_KEY": "test-secret-key"}):
            status, _, body = call("/api/health")
        self.assertEqual(status, "200 OK")
        payload = json.loads(body)
        self.assertTrue(payload["gemini_configured"])
        self.assertNotIn("test-secret-key", body.decode())

    def test_provider_list_does_not_expose_secret(self):
        with patch.dict("os.environ", {"GEMINI_API_KEY": "test-secret-key"}):
            status, _, body = call("/api/providers")
        self.assertEqual(status, "200 OK")
        payload = json.loads(body)
        self.assertIn("gemini-api", [p["id"] for p in payload["providers"]])
        self.assertNotIn("test-secret-key", body.decode())

    def test_google_oauth_reports_missing_setup(self):
        with patch.dict("os.environ", {}, clear=True):
            status, _, body = call("/api/auth/google/start")
        self.assertEqual(status, "503 Service Unavailable")
        self.assertEqual(json.loads(body)["error"], "google_oauth_not_configured")

    def test_chat_reports_missing_gemini_key(self):
        with patch.dict("os.environ", {}, clear=True):
            status, _, body = call("/api/chat", "POST", {"message": "hello"})
        self.assertEqual(status, "503 Service Unavailable")
        self.assertEqual(json.loads(body)["error"], "gemini_not_configured")

    def test_chat_validates_input(self):
        status, _, body = call("/api/chat", "POST", {"message": ""})
        self.assertEqual(status, "400 Bad Request")
        self.assertEqual(json.loads(body)["error"], "message_must_be_1_to_8000_characters")

    def test_chat_requires_json(self):
        status, _, _ = call("/api/chat", "POST", {"message": "hello"}, "text/plain")
        self.assertEqual(status, "415 Unsupported Media Type")

    def test_chat_uses_server_key_and_returns_provider_answer(self):
        fake = {"candidates": [{"content": {"parts": [{"text": "Hello from Gemini"}]}}]}
        class FakeResponse:
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def read(self, size): return json.dumps(fake).encode()
        with patch.dict("os.environ", {"GEMINI_API_KEY": "never-return-this", "GEMINI_MODEL": "gemini-2.5-flash"}):
            with patch("backend.server.urlopen", return_value=FakeResponse()) as mocked:
                status, _, body = call("/api/chat", "POST", {"message": "hello"})
        self.assertEqual(status, "200 OK")
        self.assertEqual(json.loads(body)["text"], "Hello from Gemini")
        self.assertNotIn("never-return-this", body.decode())
        self.assertIn("key=never-return-this", mocked.call_args.args[0].full_url)


    def test_catalog_endpoint_returns_safe_discovery_records(self):
        status, headers, body = call("/api/catalog")
        self.assertEqual(status, "200 OK")
        self.assertEqual(headers["Content-Type"], "application/json; charset=utf-8")
        payload = json.loads(body)
        self.assertGreater(payload["count"], 0)
        self.assertEqual(payload["count"], len(payload["tools"]))
        first = payload["tools"][0]
        self.assertIn("name", first)
        self.assertIn("verification_status", first)
        self.assertNotIn("source_record", first)

    def test_unknown_route_and_wrong_method(self):
        self.assertEqual(call("/missing")[0], "404 Not Found")
        self.assertEqual(call("/api/health", "POST")[0], "405 Method Not Allowed")


if __name__ == "__main__":
    unittest.main()
