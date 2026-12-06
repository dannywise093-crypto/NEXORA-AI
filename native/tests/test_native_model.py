import json
import tempfile
import unittest
from pathlib import Path
import torch
from nexora_native.dataset import prepare
from nexora_native.model import NexoraConfig, NexoraNativeModel
from nexora_native.tokenizer import ByteTokenizer, BPETokenizer
from nexora_native.train import load_documents, split_documents
from nexora_native.evaluate import score
from nexora_native.audit_corpus import audit_corpus, validate_approval
import hashlib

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


class PhaseThreeTrainingTests(unittest.TestCase):
    def test_document_split_keeps_documents_separate(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/"docs.jsonl"
            docs=["A"*80,"B"*80,"C"*80,"D"*80,"E"*80,"F"*80]
            path.write_text("\n".join(json.dumps({"text":value}) for value in docs),encoding="utf-8")
            encoded=load_documents(path,ByteTokenizer())
            train,val=split_documents(encoded,0.2,123)
            self.assertGreater(train.numel(),0)
            self.assertGreater(val.numel(),0)
            self.assertFalse(set(train.tolist()).intersection(set(val.tolist())) - {256,257})
    def test_held_out_evaluation_reports_finite_metrics(self):
        config=NexoraConfig(vocab_size=258,block_size=16,n_layer=1,n_head=2,n_embd=16,dropout=0.0)
        model=NexoraNativeModel(config)
        tokens=torch.randint(0,258,(75,))
        result=score(model,tokens,torch.device("cpu"))
        self.assertGreater(result["scored_tokens"],0)
        self.assertTrue(torch.isfinite(torch.tensor(result["loss"])).item())
        self.assertGreaterEqual(result["perplexity"],1.0)


class PhaseFourCorpusAuditTests(unittest.TestCase):
    def test_audit_reports_aggregate_quality_and_source_concentration(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory); data=root/"prepared.jsonl"
            rows=[{"text":f"Authorized technical document number {i} describes engineering research and model training processes.","source_id":f"source-{i % 3}"} for i in range(12)]
            data.write_text("\n".join(json.dumps(row) for row in rows)+"\n",encoding="utf-8")
            report=audit_corpus(data,min_documents=10,min_sources=3)
            self.assertTrue(report["quality_gate_passed"])
            self.assertEqual(report["documents"],12)
            self.assertEqual(report["unique_sources"],3)
            self.assertFalse(report["training_eligible"])

    def test_approval_is_bound_to_corpus_and_audit_hashes(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory); data=root/"prepared.jsonl"; audit_path=root/"audit.json"; approval_path=root/"approval.json"
            rows=[{"text":f"Distinct authorized technical document number {i} contains enough material for auditing.","source_id":f"source-{i}"} for i in range(12)]
            data.write_text("\n".join(json.dumps(row) for row in rows)+"\n",encoding="utf-8")
            report=audit_corpus(data,min_documents=10,min_sources=10)
            audit_path.write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
            approval={"corpus_sha256":hashlib.sha256(data.read_bytes()).hexdigest(),
                "audit_report_sha256":hashlib.sha256(audit_path.read_bytes()).hexdigest(),
                "reviewer":"Human reviewer","reviewed_at":"2026-12-06T12:00:00Z","approved":True,
                "rights_reviewed":True,"privacy_reviewed":True,"quality_reviewed":True,"attribution_reviewed":True}
            approval_path.write_text(json.dumps(approval),encoding="utf-8")
            self.assertTrue(validate_approval(data,audit_path,approval_path)["approved"])
            data.write_text(data.read_text(encoding="utf-8")+"\n",encoding="utf-8")
            with self.assertRaises(ValueError):
                validate_approval(data,audit_path,approval_path)

if __name__=="__main__": unittest.main()
