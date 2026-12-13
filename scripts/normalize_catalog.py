#!/usr/bin/env python3
"""Normalize imported API directories into a deduplicated, unverified review queue.

No imported record is assumed to be free, keyless, safe, or executable.
Only metadata and source provenance are copied; raw snapshots remain untouched.
"""
import json
import pathlib
import re
from urllib.parse import urlsplit, urlunsplit

ROOT = pathlib.Path(__file__).resolve().parents[1]
IMPORTS = ROOT / "catalog" / "imports"
OUTPUT = ROOT / "catalog" / "discovered.json"

ALIASES = {
    "name": ("name", "api", "title", "tool", "service"),
    "description": ("description", "summary", "about"),
    "category": ("category", "group", "type"),
    "url": ("url", "link", "website", "homepage", "official_url"),
    "documentation_url": ("documentation_url", "docs", "documentation", "api_docs"),
    "auth": ("auth", "authentication", "auth_type"),
    "https": ("https",),
    "cors": ("cors",),
}

def first_value(record, keys):
    if not isinstance(record, dict):
        return None
    lowered = {str(k).lower(): v for k, v in record.items()}
    for key in keys:
        value = lowered.get(key.lower())
        if value not in (None, ""):
            return value
    return None

def text_value(value):
    if value is None:
        return ""
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False, sort_keys=True)
    return str(value).strip()

def canonical_url(value):
    value = text_value(value)
    if not value:
        return ""
    if "://" not in value:
        value = "https://" + value
    parsed = urlsplit(value)
    if parsed.scheme.lower() not in ("http", "https") or not parsed.netloc:
        return ""
    host = parsed.netloc.lower()
    if host.startswith("www."):
        host = host[4:]
    path = re.sub(r"/+$", "", parsed.path) or ""
    return urlunsplit((parsed.scheme.lower(), host, path, parsed.query, ""))

def slug(value):
    result = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return result or "unknown-tool"

def records_from(data):
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for key in ("apis", "entries", "items", "tools", "results", "data"):
            candidate = data.get(key)
            if isinstance(candidate, list):
                return candidate
            if isinstance(candidate, dict):
                nested = records_from(candidate)
                if nested:
                    return nested
    return []

def source_label(path, manifest):
    for source in manifest.get("sources", []):
        if source.get("imported_file") == str(path.relative_to(ROOT)):
            return {
                "name": source.get("name", path.name),
                "url": source.get("url", ""),
                "license": source.get("license", "unknown"),
            }
    return {"name": path.name, "url": "", "license": "unknown"}

def normalize_record(record, source):
    name = text_value(first_value(record, ALIASES["name"]))
    if not name:
        return None
    official = canonical_url(first_value(record, ALIASES["url"]))
    docs = canonical_url(first_value(record, ALIASES["documentation_url"]))
    auth = text_value(first_value(record, ALIASES["auth"]))
    # Preserve source claims as notes; never translate them into verified auth/pricing.
    raw_https = first_value(record, ALIASES["https"])
    raw_cors = first_value(record, ALIASES["cors"])
    return {
        "id": slug(name),
        "name": name,
        "description": text_value(first_value(record, ALIASES["description"])),
        "category": text_value(first_value(record, ALIASES["category"])) or "Uncategorized",
        "official_url": official,
        "documentation_url": docs,
        "auth_claim_from_source": auth or "not-stated",
        "https_claim_from_source": text_value(raw_https) or "not-stated",
        "cors_claim_from_source": text_value(raw_cors) or "not-stated",
        "auth_type": "unknown",
        "pricing_type": "unknown-needs-verification",
        "integration_type": "rest-api-candidate",
        "verification_status": "imported-unverified",
        "executable_adapter": False,
        "source": source,
        "source_record": record,
    }

def main():
    manifest_path = IMPORTS / "manifest.json"
    if not manifest_path.exists():
        raise SystemExit("No import manifest found. Run scripts/import_catalog_sources.py first.")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    merged = {}
    duplicates = 0
    input_count = 0
    for path in sorted(IMPORTS.glob("*.json")):
        if path.name == "manifest.json":
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        source = source_label(path, manifest)
        for raw in records_from(data):
            input_count += 1
            item = normalize_record(raw, source)
            if not item:
                continue
            identity = item["official_url"] or (item["name"].casefold(), item["category"].casefold())
            if identity in merged:
                duplicates += 1
                existing = merged[identity]
                existing["also_seen_in"].append(source)
                continue
            item["also_seen_in"] = [source]
            merged[identity] = item
    output = {
        "schema_version": 1,
        "generated_at": manifest.get("generated_at"),
        "notice": "Imported, deduplicated review queue. Auth, price, endpoint behavior, terms and privacy are unverified. No adapters are executable.",
        "input_record_count": input_count,
        "unique_candidate_count": len(merged),
        "duplicate_count": duplicates,
        "tools": sorted(merged.values(), key=lambda x: (x["category"].casefold(), x["name"].casefold())),
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Normalized {input_count} source records into {len(merged)} unique candidates ({duplicates} duplicates).")
    print("All normalized records remain unverified and non-executable.")

if __name__ == "__main__":
    main()
