import json
import tempfile
import unittest
from argparse import Namespace
from pathlib import Path
from unittest.mock import patch

from nexora_native.train_tokenizer import train


class TokenizerTrainingGateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.corpus = self.root / "prepared.jsonl"
        self.corpus.write_text(json.dumps({"text": "A valid training example for NEXORA."}) + "\\n", encoding="utf-8")
        self.report = self.root / "readiness.json"
        self.write_report(complete=True)
        self.output = self.root / "tokenizer.json"

    def tearDown(self):
        self.tmp.cleanup()

    def write_report(self, complete):
        self.report.write_text(json.dumps({
            "format": "nexora-free-phase4-readiness-v1",
            "model_id": "nexora-free", "phase": 4,
            "phase4_complete": complete, "training_authorized": complete,
            "blockers": [] if complete else ["training_authorized is not explicitly true"],
        }), encoding="utf-8")

    def args(self):
        return Namespace(data=self.corpus, readiness_report=self.report,
                         output=self.output, vocab_size=512,
                         min_frequency=2, limit=None)

    def fake_train(self, corpus, output, vocab_size, min_frequency, limit):
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("test-tokenizer", encoding="utf-8")
        return type("Tokenizer", (), {
            "tokenizer_type": "bpe-bytelevel", "vocab_size": 512,
            "bos_token_id": 1, "eos_token_id": 2,
        })()

    def test_refuses_incomplete_phase4(self):
        self.write_report(complete=False)
        with patch("nexora_native.train_tokenizer.BPETokenizer.train") as mocked:
            with self.assertRaisesRegex(ValueError, "not complete"):
                train(self.args())
            mocked.assert_not_called()

    def test_rejects_wrong_report_format(self):
        self.report.write_text(json.dumps({"phase4_complete": True, "training_authorized": True}))
        with self.assertRaisesRegex(ValueError, "Unrecognized"):
            train(self.args())

    def test_rejects_malformed_corpus_before_training(self):
        self.corpus.write_text('{"text": "ok"}\\nnot-json\\n', encoding="utf-8")
        with patch("nexora_native.train_tokenizer.BPETokenizer.train") as mocked:
            with self.assertRaisesRegex(ValueError, "line 2"):
                train(self.args())
            mocked.assert_not_called()

    def test_rejects_empty_corpus(self):
        self.corpus.write_text("", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "no usable records"):
            train(self.args())

    def test_writes_reproducibility_manifest(self):
        with patch("nexora_native.train_tokenizer.BPETokenizer.train", side_effect=self.fake_train):
            manifest = train(self.args())
        self.assertEqual(manifest["phase"], 5)
        self.assertEqual(manifest["record_count_used"], 1)
        self.assertEqual(len(manifest["training_corpus_sha256"]), 64)
        self.assertEqual(len(manifest["tokenizer_sha256"]), 64)
        saved = json.loads(self.output.with_suffix(".manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(saved, manifest)


if __name__ == "__main__":
    unittest.main()
