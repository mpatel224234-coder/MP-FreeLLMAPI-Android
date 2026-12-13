"""Local-first WSGI backend for MP AI Hub.

Run: python -m backend.server
Set GEMINI_API_KEY in the server environment to enable Gemini chat.
The key is never sent to the browser or returned by an API endpoint.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from wsgiref.simple_server import make_server

from backend.auth.flow import OAuthTransactionStore

ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT / "config" / "auth-providers.json"
INDEX_PATH = ROOT / "app" / "index.html"
TRANSACTIONS = OAuthTransactionStore()
MAX_BODY_BYTES = 32_000
GEMINI_API_ROOT = "https://generativelanguage.googleapis.com/v1beta/models"


def _json(start_response, status: str, payload: dict):
    body = json.dumps(payload).encode("utf-8")
    start_response(status, [("Content-Type", "application/json; charset=utf-8"),
                            ("Content-Length", str(len(body))),
                            ("Cache-Control", "no-store"),
                            ("X-Content-Type-Options", "nosniff")])
    return [body]


def _read_json_body(environ):
    try:
        length = int(environ.get("CONTENT_LENGTH") or "0")
    except ValueError:
        raise ValueError("invalid_content_length")
    if length < 1 or length > MAX_BODY_BYTES:
        raise ValueError("body_size_invalid")
    raw = environ["wsgi.input"].read(length)
    try:
        payload = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise ValueError("invalid_json")
    if not isinstance(payload, dict):
        raise ValueError("json_object_required")
    return payload


def _gemini_generate(message: str):
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        return None, "gemini_not_configured"
    model = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash").strip()
    if not model or any(ch not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._-" for ch in model):
        return None, "invalid_model_configuration"
    url = f"{GEMINI_API_ROOT}/{model}:generateContent?{urlencode({'key': api_key})}"
    payload = {"contents": [{"role": "user", "parts": [{"text": message}]}]}
    request = Request(url, data=json.dumps(payload).encode("utf-8"),
                      headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urlopen(request, timeout=45) as response:
            result = json.loads(response.read(1_000_000).decode("utf-8"))
    except HTTPError as exc:
        # Do not return provider response bodies; they may contain sensitive diagnostics.
        if exc.code in (401, 403):
            return None, "gemini_auth_failed_check_key_or_permissions"
        if exc.code == 429:
            return None, "gemini_quota_or_rate_limit"
        return None, "gemini_provider_error"
    except (URLError, TimeoutError, OSError, ValueError):
        return None, "gemini_connection_error"
    try:
        text = "".join(part.get("text", "") for part in result["candidates"][0]["content"]["parts"])
    except (KeyError, IndexError, TypeError):
        return None, "gemini_empty_or_unexpected_response"
    return text, None


def application(environ, start_response):
    method = environ.get("REQUEST_METHOD", "GET").upper()
    path = environ.get("PATH_INFO", "/")

    if path == "/api/chat":
        if method != "POST":
            return _json(start_response, "405 Method Not Allowed", {"error": "method_not_allowed"})
        if environ.get("CONTENT_TYPE", "").split(";")[0].strip().lower() != "application/json":
            return _json(start_response, "415 Unsupported Media Type", {"error": "application_json_required"})
        try:
            payload = _read_json_body(environ)
        except ValueError as exc:
            return _json(start_response, "400 Bad Request", {"error": str(exc)})
        message = payload.get("message")
        if not isinstance(message, str) or not message.strip() or len(message) > 8000:
            return _json(start_response, "400 Bad Request", {"error": "message_must_be_1_to_8000_characters"})
        answer, error = _gemini_generate(message.strip())
        if error:
            status = "503 Service Unavailable" if error == "gemini_not_configured" else "502 Bad Gateway"
            return _json(start_response, status, {"error": error})
        return _json(start_response, "200 OK", {"provider": "gemini", "model": os.environ.get("GEMINI_MODEL", "gemini-2.5-flash"), "text": answer})

    if method != "GET":
        return _json(start_response, "405 Method Not Allowed", {"error": "method_not_allowed"})

    if path == "/api/health":
        return _json(start_response, "200 OK", {
            "status": "ok", "service": "mp-ai-hub",
            "gemini_configured": bool(os.environ.get("GEMINI_API_KEY")),
            "google_sign_in_configured": bool(os.environ.get("GOOGLE_OAUTH_CLIENT_ID") and os.environ.get("GOOGLE_OAUTH_REDIRECT_URI"))
        })

    if path == "/api/catalog":
        catalog_path = ROOT / "catalog" / "discovered.json"
        try:
            catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
            tools = catalog.get("tools", [])
            public_tools = []
            for item in tools:
                record = item.get("source_record", {})
                public_tools.append({
                    "id": item.get("id", ""),
                    "name": item.get("name", ""),
                    "category": item.get("category", "Other"),
                    "description": item.get("description", ""),
                    "auth_type": item.get("auth_type", "unknown"),
                    "pricing_type": item.get("pricing_type", "unknown-needs-verification"),
                    "verification_status": item.get("verification_status", "imported-unverified"),
                    "documentation_url": item.get("documentation_url") or record.get("docs_url") or item.get("official_url", ""),
                    "terms_url": item.get("terms_or_limits_url") or record.get("pricing_or_limits_url", ""),
                    "executable_adapter": bool(item.get("executable_adapter", False))
                })
            return _json(start_response, "200 OK", {
                "count": len(public_tools),
                "notice": catalog.get("notice", "Catalog entries require verification."),
                "tools": public_tools
            })
        except (OSError, ValueError, TypeError):
            return _json(start_response, "500 Internal Server Error", {"error": "catalog_unavailable"})

    if path == "/api/providers":
        data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        public = [{"id": item["id"], "name": item["name"],
                   "connection_type": item["connection_type"],
                   "purpose": item["purpose"],
                   "status": "configured" if item["id"] == "gemini-api" and os.environ.get("GEMINI_API_KEY") else item.get("status", "not_configured")}
                  for item in data.get("providers", [])]
        return _json(start_response, "200 OK", {"providers": public})

    if path == "/api/auth/google/start":
        client_id = os.environ.get("GOOGLE_OAUTH_CLIENT_ID", "").strip()
        redirect_uri = os.environ.get("GOOGLE_OAUTH_REDIRECT_URI", "").strip()
        if not client_id or not redirect_uri.startswith("https://"):
            return _json(start_response, "503 Service Unavailable", {
                "error": "google_oauth_not_configured",
                "required_environment": ["GOOGLE_OAUTH_CLIENT_ID", "GOOGLE_OAUTH_REDIRECT_URI"]
            })
        tx, challenge = TRANSACTIONS.create("google-sign-in", redirect_uri)
        query = urlencode({
            "client_id": client_id, "redirect_uri": redirect_uri,
            "response_type": "code", "scope": "openid email profile",
            "state": tx.state, "nonce": tx.nonce,
            "code_challenge": challenge, "code_challenge_method": "S256"
        })
        return _json(start_response, "200 OK", {
            "authorization_url": "https://accounts.google.com/o/oauth2/v2/auth?" + query,
            "expires_in_seconds": TRANSACTIONS.ttl_seconds,
            "note": "Authorization URL only; callback exchange and ID-token validation are not yet implemented."
        })

    if path in ("/", "/index.html"):
        try:
            body = INDEX_PATH.read_bytes()
        except OSError:
            return _json(start_response, "500 Internal Server Error", {"error": "hub_ui_missing"})
        start_response("200 OK", [("Content-Type", "text/html; charset=utf-8"),
                                  ("Content-Length", str(len(body))),
                                  ("Cache-Control", "no-store"),
                                  ("X-Content-Type-Options", "nosniff")])
        return [body]

    return _json(start_response, "404 Not Found", {"error": "not_found"})


def main():
    # Localhost by default. Do not expose this development server publicly.
    host = os.environ.get("HUB_HOST", "127.0.0.1")
    port = int(os.environ.get("HUB_PORT", "8080"))
    print(f"MP AI Hub: http://{host}:{port}")
    make_server(host, port, application).serve_forever()


if __name__ == "__main__":
    main()
