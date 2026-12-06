import json
import tempfile
import unittest
from pathlib import Path

from nexora_native.audit_dataset import audit


class DatasetAuditTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.registry = self.root / "registry.json"
        self.input = self.root / "input.jsonl"
        self.output = self.root / "prepared.jsonl"
        self.report = self.root / "report.json"
        self.source = {
            "source_id": "approved-demo",
            "status": "approved",
            "rights_confirmed": True,
            "approved_revision": "abc123",
            "approved_splits": ["train"],
            "declared_license": "CC0-1.0",
            "coverage": ["general_language_and_knowledge"],
            "url": "https://example.invalid/source",
            "attribution_requirements": "No attribution required by verified source terms",
        }

    def tearDown(self):
        self.tmp.cleanup()

    def write_registry(self, source=None):
        self.registry.write_text(json.dumps({
            "model_id": "nexora-free", "phase": 4,
            "sources": [source if source is not None else self.source],
        }), encoding="utf-8")

    def write_rows(self, rows):
        self.input.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")

    def valid_row(self):
        return {
            "text": "This is a sufficiently long, harmless example record for corpus audit testing.",
            "source_id": "approved-demo",
            "source_revision": "abc123",
            "split": "train",
            "license": "CC0-1.0",
            "category": "general_language_and_knowledge",
        }

    def test_accepts_only_human_approved_pinned_records(self):
        self.write_registry()
        self.write_rows([self.valid_row()])
        result = audit(self.input, self.registry, self.output, self.report)
        self.assertEqual(result["counts"]["accepted"], 1)
        self.assertFalse(result["training_authorized"])
        self.assertTrue(self.output.exists())

    def test_rejects_unapproved_source(self):
        source = dict(self.source, status="pending_human_review", rights_confirmed=False)
        self.write_registry(source)
        self.write_rows([self.valid_row()])
        with self.assertRaises(ValueError):
            audit(self.input, self.registry, self.output, self.report)
        self.assertFalse(self.output.exists())

    def test_rejects_wrong_revision_and_split(self):
        self.write_registry()
        row = self.valid_row()
        row["source_revision"] = "different"
        row["split"] = "test"
        self.write_rows([row])
        with self.assertRaises(ValueError):
            audit(self.input, self.registry, self.output, self.report)
        self.assertFalse(self.output.exists())

    def test_rejects_license_mismatch(self):
        self.write_registry()
        row = self.valid_row()
        row["license"] = "CC-BY-4.0"
        self.write_rows([row])
        with self.assertRaises(ValueError):
            audit(self.input, self.registry, self.output, self.report)

    def test_deduplicates_normalized_text(self):
        self.write_registry()
        first = self.valid_row()
        second = dict(first, text="  THIS IS A SUFFICIENTLY LONG, HARMLESS EXAMPLE RECORD FOR CORPUS AUDIT TESTING.  ")
        self.write_rows([first, second])
        result = audit(self.input, self.registry, self.output, self.report)
        self.assertEqual(result["counts"]["accepted"], 1)
        self.assertEqual(result["counts"]["duplicate"], 1)


if __name__ == "__main__":
    unittest.main()
