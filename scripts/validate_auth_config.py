#!/usr/bin/env python3
"""Validate the non-secret authorization provider registry."""
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "config" / "auth-providers.json"
SECRET_KEY = re.compile(r"^(client_secret|api_key|access_token|refresh_token|private_key|password)$", re.I)
ALLOWED_TYPES = {"oidc", "oauth2", "api_key", "anonymous"}


def fail(message: str) -> None:
    print(f"ERROR: {message}", file=sys.stderr)
    raise SystemExit(1)


def main() -> None:
    try:
        data = json.loads(CONFIG.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        fail(f"cannot read provider registry: {exc}")

    if data.get("schema_version") != 1 or not isinstance(data.get("providers"), list):
        fail("invalid registry header or providers list")

    seen = set()
    for provider in data["providers"]:
        if not isinstance(provider, dict):
            fail("provider entries must be objects")
        provider_id = provider.get("id")
        if not isinstance(provider_id, str) or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", provider_id):
            fail(f"invalid provider id: {provider_id!r}")
        if provider_id in seen:
            fail(f"duplicate provider id: {provider_id}")
        seen.add(provider_id)

        if provider.get("connection_type") not in ALLOWED_TYPES:
            fail(f"{provider_id}: unsupported connection_type")
        if provider.get("purpose") not in {"hub_identity", "model_provider", "optional_tool_provider"}:
            fail(f"{provider_id}: unsupported purpose")

        # This file is metadata only: reject secret-like field names at any depth.
        stack = [provider]
        while stack:
            current = stack.pop()
            if isinstance(current, dict):
                for key, value in current.items():
                    if SECRET_KEY.search(str(key)):
                        fail(f"{provider_id}: secret-like field name is forbidden: {key}")
                    stack.append(value)
            elif isinstance(current, list):
                stack.extend(current)

        for field in ("authorization_endpoint", "token_endpoint", "documentation_url"):
            value = provider.get(field)
            if value is not None:
                parsed = urlparse(value)
                if parsed.scheme != "https" or not parsed.netloc:
                    fail(f"{provider_id}: {field} must be an HTTPS URL")

        if provider.get("connection_type") in {"oidc", "oauth2"} and provider.get("pkce_required") is not True:
            fail(f"{provider_id}: OAuth/OIDC entries must require PKCE")

    print(f"Validated {len(seen)} non-secret authorization provider definitions.")


if __name__ == "__main__":
    main()
