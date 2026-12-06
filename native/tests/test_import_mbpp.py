import json
import tempfile
import unittest
from pathlib import Path

from nexora_native.import_mbpp import normalize


REVISION = "4bb6404fdc6cacfda99d4ac4205087b89d32030c"


class MbppImportTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.registry = self.root / "registry.json"
        self.source = {
            "source_id": "google-research-mbpp",
            "status": "approved",
            "rights_confirmed": True,
            "approved_revision": REVISION,
            "approved_splits": ["train", "validation"],
            "declared_license": "CC-BY-4.0",
            "attribution_requirements": "Credit Austin et al. (2021), link CC-BY-4.0, identify modifications.",
        }
        self.write_registry()
        self.input = self.root / "mbpp.jsonl"
        self.output = self.root / "normalized.jsonl"

    def tearDown(self):
        self.tmp.cleanup()

    def write_registry(self, source=None):
        self.registry.write_text(json.dumps({
            "model_id": "nexora-free", "phase": 4,
            "sources": [source if source is not None else self.source],
        }), encoding="utf-8")

    def write_rows(self, rows):
        self.input.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")

    @staticmethod
    def row(task_id):
        return {"task_id": task_id, "text": "Write a function that returns the sum of two integers.",
                "code": "def add(a, b):\n    return a + b",
                "test_list": ["assert add(1, 2) == 3"]}

    def test_keeps_train_and_validation_but_excludes_test_and_prompt(self):
        self.write_rows([self.row(2), self.row(11), self.row(511), self.row(601)])
        result = normalize(self.input, self.registry, REVISION, self.output)
        self.assertEqual(result["counts"]["train"], 1)
        self.assertEqual(result["counts"]["validation"], 1)
        self.assertEqual(result["counts"]["excluded_prompt_or_test"], 2)
        records = [json.loads(line) for line in self.output.read_text(encoding="utf-8").splitlines()]
        self.assertEqual({row["source_record_id"] for row in records},
                         {"mbpp-task-511", "mbpp-task-601"})

    def test_rejects_unapproved_source(self):
        self.write_registry(dict(self.source, status="pending_human_review", rights_confirmed=False))
        self.write_rows([self.row(601)])
        with self.assertRaises(ValueError):
            normalize(self.input, self.registry, REVISION, self.output)

    def test_rejects_revision_mismatch(self):
        self.write_rows([self.row(601)])
        with self.assertRaises(ValueError):
            normalize(self.input, self.registry, "wrong-revision", self.output)

    def test_requires_attribution_record(self):
        self.write_registry(dict(self.source, attribution_requirements=""))
        self.write_rows([self.row(601)])
        with self.assertRaises(ValueError):
            normalize(self.input, self.registry, REVISION, self.output)

    def test_rejects_duplicate_task_ids(self):
        self.write_rows([self.row(601), self.row(601)])
        result = normalize(self.input, self.registry, REVISION, self.output)
        self.assertEqual(result["counts"]["train"], 1)
        self.assertEqual(result["counts"]["duplicate_task_id"], 1)


if __name__ == "__main__":
    unittest.main()
