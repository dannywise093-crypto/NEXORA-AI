import json
import tempfile
import unittest
from pathlib import Path

from nexora_native.check_phase4_readiness import assess


class Phase4ReadinessTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.manifest = self.root / "manifest.json"
        self.registry = self.root / "registry.json"
        self.source = {
            "source_id": "sample", "status": "approved", "rights_confirmed": True,
            "approved_revision": "abc123", "approved_splits": ["train", "validation"],
            "declared_license": "CC0-1.0", "attribution_requirements": "Reviewed",
            "coverage": ["general_language_and_knowledge"],
        }
        self.manifest_source = {
            "source_id": "sample", "decision": "approved", "rights_confirmed": True,
            "license_id": "CC0-1.0",
        }
        self.base_manifest = {
            "model_id": "nexora-free", "phase": 4,
            "coverage_targets": ["general_language_and_knowledge"],
            "sources": [self.manifest_source],
            "approvals": {"rights_review": "approved", "privacy_review": "approved",
                          "quality_review": "approved", "final_corpus_approval": "approved"},
            "corpus_artifacts": {}, "training_authorized": False,
        }
        self.write_inputs(self.base_manifest, [self.source])

    def tearDown(self):
        self.tmp.cleanup()

    def write_inputs(self, manifest, sources):
        self.manifest.write_text(json.dumps(manifest), encoding="utf-8")
        self.registry.write_text(json.dumps({
            "model_id": "nexora-free", "phase": 4, "sources": sources,
        }), encoding="utf-8")

    def test_pending_training_authorization_is_blocked(self):
        result = assess(self.manifest, self.registry, self.root)
        self.assertFalse(result["phase4_complete"])
        self.assertFalse(result["training_authorized"])
        self.assertTrue(any("training_authorized" in item for item in result["blockers"]))

    def test_registry_and_manifest_approval_must_match(self):
        pending = dict(self.source, status="pending_human_review", rights_confirmed=False)
        self.write_inputs(self.base_manifest, [pending])
        result = assess(self.manifest, self.registry, self.root)
        self.assertFalse(result["phase4_complete"])
        self.assertEqual(result["approved_sources"], [])

    def test_detects_missing_coverage(self):
        manifest = dict(self.base_manifest, coverage_targets=[
            "general_language_and_knowledge", "mathematics_and_reasoning"])
        self.write_inputs(manifest, [self.source])
        result = assess(self.manifest, self.registry, self.root)
        self.assertIn("mathematics_and_reasoning", result["missing_coverage"])


if __name__ == "__main__":
    unittest.main()
