import json
import tempfile
import unittest
from pathlib import Path
import torch
from nexora_native.dataset import prepare
from nexora_native.model import NexoraConfig, NexoraNativeModel
from nexora_native.tokenizer import ByteTokenizer, BPETokenizer

class ByteTokenizerTests(unittest.TestCase):
    def test_round_trip_unicode(self):
        tokenizer=ByteTokenizer(); original="NEXORA — engineering intelligence 你好"
        self.assertEqual(tokenizer.decode(tokenizer.encode(original)),original)
    def test_rejects_invalid_token_ids(self):
        with self.assertRaises(ValueError): ByteTokenizer().decode([999])
        with self.assertRaises(TypeError): ByteTokenizer().decode([True])

class DatasetPreparationTests(unittest.TestCase):
    def test_requires_rights_and_deduplicates(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory); source=root/"raw.jsonl"; output=root/"clean.jsonl"; manifest=root/"manifest.json"
            text="A transformer language model learns statistical patterns from an authorized training corpus."
            rows=[
                {"text":text,"source_id":"book-1","license":"CC0-1.0","rights_confirmed":True},
                {"text":text.upper(),"source_id":"book-1-copy","license":"CC0-1.0","rights_confirmed":True},
                {"text":"Unverified material should not enter the model training corpus.","source_id":"unknown","license":"UNKNOWN","rights_confirmed":True}
            ]
            source.write_text("\n".join(json.dumps(row) for row in rows)+"\n",encoding="utf-8")
            result=prepare(source,output,manifest,min_chars=20)
            self.assertEqual(result["records"]["accepted"],1)
            self.assertEqual(result["records"]["duplicate"],1)
            self.assertEqual(result["records"]["rights_not_verified"],1)
            self.assertTrue(manifest.is_file())
    def test_rejects_email_like_personal_data(self):
        from nexora_native.dataset import sensitive_reason
        self.assertIsNotNone(sensitive_reason("Contact person@example.com for details"))

class BPETokenizerTests(unittest.TestCase):
    def test_train_save_load_round_trip(self):
        try:
            import tokenizers  # noqa: F401
        except ImportError:
            self.skipTest("tokenizers package not installed")
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory); corpus=root/"corpus.jsonl"; artifact=root/"tokenizer.json"
            texts=["NEXORA builds engineering intelligence and research tools.",
                   "A language model predicts the next token in a sequence.",
                   "Engineering research uses evidence, testing, and careful measurement."]
            corpus.write_text("\n".join(json.dumps({"text":t}) for t in texts),encoding="utf-8")
            tokenizer=BPETokenizer.train(corpus,artifact,vocab_size=512,min_frequency=1)
            restored=BPETokenizer.load(artifact)
            sample="NEXORA engineering — 你好"
            self.assertEqual(restored.decode(restored.encode(sample)),sample)
            self.assertEqual(tokenizer.vocab_size,restored.vocab_size)

class NativeModelTests(unittest.TestCase):
    def test_forward_logits_and_loss(self):
        config=NexoraConfig(vocab_size=258,block_size=16,n_layer=2,n_head=2,n_embd=32,dropout=0.0)
        model=NexoraNativeModel(config); tokens=torch.randint(0,258,(2,12))
        logits,loss=model(tokens,tokens)
        self.assertEqual(tuple(logits.shape),(2,12,258))
        self.assertIsNotNone(loss); self.assertTrue(torch.isfinite(loss).item())
    def test_rejects_invalid_head_dimension(self):
        with self.assertRaises(ValueError): NexoraNativeModel(NexoraConfig(n_embd=31,n_head=2))

if __name__=="__main__": unittest.main()
