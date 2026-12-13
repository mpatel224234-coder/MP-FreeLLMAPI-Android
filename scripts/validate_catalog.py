#!/usr/bin/env python3
"""Validate the hand-maintained seed catalog using only Python's standard library."""
import json
import re
import sys
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "catalog" / "seed.json"
ALLOWED_AUTH = {"none", "optional", "required", "unknown"}
ALLOWED_PRICING = {"free", "freemium", "free-tier", "trial", "paid", "unknown-needs-verification"}
ALLOWED_INTEGRATION = {"rest-api-candidate", "mcp-server", "web-app", "local-tool", "sdk", "other"}
ALLOWED_STATUS = {"candidate", "imported-unverified", "reviewed", "verified", "disabled"}
ID_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")

def fail(message):
    print(f"ERROR: {message}", file=sys.stderr)
    return False

def valid_url(value):
    parsed = urlparse(value)
    return parsed.scheme == "https" and bool(parsed.netloc)

def main():
    try:
        data = json.loads(CATALOG.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return 1 if fail(f"cannot read {CATALOG}: {exc}") else 1

    errors = []
    for key in ("schema_version", "generated_at", "attribution", "notice", "tools"):
        if key not in data:
            errors.append(f"missing top-level field: {key}")
    if data.get("schema_version") != 1:
        errors.append("schema_version must be 1")
    try:
        date.fromisoformat(data.get("generated_at", ""))
    except ValueError:
        errors.append("generated_at must be an ISO date (YYYY-MM-DD)")
    if not isinstance(data.get("attribution"), list) or not data["attribution"]:
        errors.append("attribution must be a non-empty list")
    if not isinstance(data.get("tools"), list) or not data["tools"]:
        errors.append("tools must be a non-empty list")

    ids = set()
    required = ("id", "name", "category", "description", "auth_type", "pricing_type",
                "integration_type", "documentation_url", "terms_or_limits_url",
                "verification_status", "executable_adapter")
    for index, tool in enumerate(data.get("tools", [])):
        where = f"tools[{index}]"
        if not isinstance(tool, dict):
            errors.append(f"{where} must be an object")
            continue
        for field in required:
            if field not in tool:
                errors.append(f"{where} missing {field}")
        tool_id = tool.get("id")
        if isinstance(tool_id, str):
            if not ID_RE.fullmatch(tool_id):
                errors.append(f"{where}.id is not a lowercase kebab-case identifier")
            if tool_id in ids:
                errors.append(f"duplicate tool id: {tool_id}")
            ids.add(tool_id)
        for field in ("name", "category", "description"):
            if not isinstance(tool.get(field), str) or not tool[field].strip():
                errors.append(f"{where}.{field} must be a non-empty string")
        for field, allowed in (("auth_type", ALLOWED_AUTH), ("pricing_type", ALLOWED_PRICING),
                               ("integration_type", ALLOWED_INTEGRATION), ("verification_status", ALLOWED_STATUS)):
            if tool.get(field) not in allowed:
                errors.append(f"{where}.{field} has unsupported value: {tool.get(field)!r}")
        for field in ("documentation_url", "terms_or_limits_url"):
            if not isinstance(tool.get(field), str) or not valid_url(tool[field]):
                errors.append(f"{where}.{field} must be an HTTPS URL")
        if not isinstance(tool.get("executable_adapter"), bool):
            errors.append(f"{where}.executable_adapter must be boolean")
        if tool.get("executable_adapter") is True and tool.get("verification_status") != "verified":
            errors.append(f"{where}: executable_adapter=true requires verification_status=verified")

    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1
    print(f"Catalog validation passed: {len(ids)} unique candidates.")
    print("Note: structural validation does not live-test APIs or verify pricing/authentication.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
