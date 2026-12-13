#!/usr/bin/env python3
"""Import attributed public API discovery snapshots into this repository.

The importer deliberately labels imported community listings as unverified
candidates. It does not probe endpoints, bypass authentication, or create
working adapters. Run from repository root.
"""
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

def fetch_json(url):
    request = urllib.request.Request(url, headers={"User-Agent": "UniversalToolsCatalog/0.1"})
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
        if isinstance(data, list):\n            records = data\n        elif isinstance(data, dict):\n            records = data.get("apis", data.get("entries", []))\n        else:\n            records = []\n        count = len(records) if isinstance(records, list) else 0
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
