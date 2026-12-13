import json
import unittest
from io import BytesIO
from unittest.mock import patch

from backend.server import application


def call(path, method="GET"):
    captured = {}
    def start_response(status, headers):
        captured["status"] = status
        captured["headers"] = headers
    environ = {"REQUEST_METHOD": method, "PATH_INFO": path}
    body = b"".join(application(environ, start_response))
    return captured["status"], dict(captured["headers"]), body


class BackendApiTests(unittest.TestCase):
    def test_health_is_explicit_about_preview_state(self):
        status, _, body = call("/api/health")
        self.assertEqual(status, "200 OK")
        payload = json.loads(body)
        self.assertEqual(payload["status"], "ok")
        self.assertFalse(payload["auth_live"])

    def test_provider_list_never_exposes_secrets(self):
        status, _, body = call("/api/providers")
        self.assertEqual(status, "200 OK")
        payload = json.loads(body)
        self.assertIn("gemini-api", [p["id"] for p in payload["providers"]])
        self.assertNotIn("api_key", body.decode().lower())

    def test_google_oauth_reports_missing_setup(self):
        with patch.dict("os.environ", {}, clear=True):
            status, _, body = call("/api/auth/google/start")
        self.assertEqual(status, "503 Service Unavailable")
        self.assertEqual(json.loads(body)["error"], "google_oauth_not_configured")

    def test_unknown_route(self):
        status, _, _ = call("/missing")
        self.assertEqual(status, "404 Not Found")

    def test_non_get_is_rejected(self):
        status, _, _ = call("/api/health", "POST")
        self.assertEqual(status, "405 Method Not Allowed")


if __name__ == "__main__":
    unittest.main()
