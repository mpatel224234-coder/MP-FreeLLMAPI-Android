#!/usr/bin/env python3
"""Import attributed public API discovery snapshots; never treats imports as verified."""
import json
import pathlib
import urllib.request
from datetime import datetime, timezone

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "catalog" / "imports"
SOURCES = [
    {
        "name": "BM804/free-public-apis curated catalog",
        "url": "https://raw.githubusercontent.com/BM804/free-public-apis/main/docs/data/apis.json",
        "file": "bm804-curated.json",
        "license": "MIT",
    },
    {
        "name": "BM804/free-public-apis community snapshot",
        "url": "https://raw.githubusercontent.com/BM804/free-public-apis/main/docs/data/community-apis.json",
        "file": "public-apis-community.json",
        "license": "MIT; upstream public-apis attribution retained by source",
    },
]

def extract_records(data):
    """Accept common directory export shapes without assuming every JSON is a list."""
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for key in ("apis", "entries", "items", "tools", "results", "data"):
            value = data.get(key)
            if isinstance(value, list):
                return value
            if isinstance(value, dict):
                nested = extract_records(value)
                if nested:
                    return nested
    return []

def fetch_json(url):
    request = urllib.request.Request(url, headers={"User-Agent": "UniversalToolsCatalog/0.2"})
    with urllib.request.urlopen(request, timeout=45) as response:
        return json.load(response)

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "notice": "Imported discovery data only. Entries are not automatically executable or verified as free.",
        "sources": [],
    }
    for source in SOURCES:
        data = fetch_json(source["url"])
        path = OUT / source["file"]
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        count = len(extract_records(data))
        manifest["sources"].append({
            **source,
            "imported_file": str(path.relative_to(ROOT)),
            "record_count": count,
            "status": "imported-unverified",
        })
        print(f"Imported {source['name']}: {count} records")
    (OUT / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

if __name__ == "__main__":
    main()
