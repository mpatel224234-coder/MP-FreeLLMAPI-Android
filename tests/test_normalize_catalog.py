import importlib.util
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("normalize_catalog", ROOT / "scripts" / "normalize_catalog.py")
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)

class NormalizeCatalogTests(unittest.TestCase):
    def test_url_canonicalization(self):
        self.assertEqual(MODULE.canonical_url("https://www.Example.com/path/#part"), "https://example.com/path")

    def test_unknown_access_is_not_promoted(self):
        item = MODULE.normalize_record({"API": "Example", "Link": "https://example.com", "Auth": ""}, {"name": "fixture"})
        self.assertEqual(item["auth_type"], "unknown")
        self.assertEqual(item["pricing_type"], "unknown-needs-verification")
        self.assertFalse(item["executable_adapter"])

    def test_missing_name_is_skipped(self):
        self.assertIsNone(MODULE.normalize_record({"Description": "No name"}, {"name": "fixture"}))

    def test_nested_record_container(self):
        self.assertEqual(MODULE.records_from({"data": {"items": [{"name": "A"}]}}), [{"name": "A"}])

if __name__ == "__main__":
    unittest.main()
