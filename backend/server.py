"""Minimal runnable WSGI backend for the MP AI Hub preview.

Run: python -m backend.server
This serves the web UI and safe status endpoints. OAuth token exchange and
persistent encrypted credential storage are intentionally not enabled yet.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from urllib.parse import urlencode
from wsgiref.simple_server import make_server

from backend.auth.flow import OAuthTransactionStore

ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT / "config" / "auth-providers.json"
INDEX_PATH = ROOT / "app" / "index.html"
TRANSACTIONS = OAuthTransactionStore()


def _json(start_response, status: str, payload: dict):
    body = json.dumps(payload).encode("utf-8")
    start_response(status, [("Content-Type", "application/json; charset=utf-8"),
                            ("Content-Length", str(len(body))),
                            ("Cache-Control", "no-store")])
    return [body]


def application(environ, start_response):
    method = environ.get("REQUEST_METHOD", "GET").upper()
    path = environ.get("PATH_INFO", "/")

    if method != "GET":
        return _json(start_response, "405 Method Not Allowed", {"error": "method_not_allowed"})

    if path == "/api/health":
        return _json(start_response, "200 OK", {
            "status": "ok",
            "service": "mp-ai-hub",
            "auth_live": False,
            "message": "Preview backend is running; OAuth callback and token vault are not enabled."
        })

    if path == "/api/providers":
        data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        public = []
        for item in data.get("providers", []):
            public.append({
                "id": item["id"],
                "name": item["name"],
                "connection_type": item["connection_type"],
                "purpose": item["purpose"],
                "status": item.get("status", "not_configured")
            })
        return _json(start_response, "200 OK", {"providers": public})

    if path == "/api/auth/google/start":
        client_id = os.environ.get("GOOGLE_OAUTH_CLIENT_ID", "").strip()
        redirect_uri = os.environ.get("GOOGLE_OAUTH_REDIRECT_URI", "").strip()
        if not client_id or not redirect_uri.startswith("https://"):
            return _json(start_response, "503 Service Unavailable", {
                "error": "google_oauth_not_configured",
                "required_environment": [
                    "GOOGLE_OAUTH_CLIENT_ID",
                    "GOOGLE_OAUTH_REDIRECT_URI"
                ],
                "message": "Register a Google OAuth web client and HTTPS callback first."
            })
        tx, challenge = TRANSACTIONS.create("google-sign-in", redirect_uri)
        query = urlencode({
            "client_id": client_id,
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "scope": "openid email profile",
            "state": tx.state,
            "nonce": tx.nonce,
            "code_challenge": challenge,
            "code_challenge_method": "S256",
            "access_type": "offline"
        })
        return _json(start_response, "200 OK", {
            "authorization_url": "https://accounts.google.com/o/oauth2/v2/auth?" + query,
            "expires_in_seconds": TRANSACTIONS.ttl_seconds,
            "note": "This creates the authorization URL only. Callback validation, code exchange, ID-token verification, and encrypted token storage are not yet implemented."
        })

    if path == "/" or path == "/index.html":
        try:
            body = INDEX_PATH.read_bytes()
        except OSError:
            return _json(start_response, "500 Internal Server Error", {"error": "hub_ui_missing"})
        start_response("200 OK", [("Content-Type", "text/html; charset=utf-8"),
                                  ("Content-Length", str(len(body))),
                                  ("Cache-Control", "no-store")])
        return [body]

    return _json(start_response, "404 Not Found", {"error": "not_found"})


def main():
    host = os.environ.get("HUB_HOST", "127.0.0.1")
    port = int(os.environ.get("HUB_PORT", "8080"))
    print(f"MP AI Hub preview backend: http://{host}:{port}")
    make_server(host, port, application).serve_forever()


if __name__ == "__main__":
    main()
