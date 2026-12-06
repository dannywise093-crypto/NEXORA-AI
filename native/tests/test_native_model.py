import unittest

import torch

from nexora_native.model import NexoraConfig, NexoraNativeModel
from nexora_native.tokenizer import ByteTokenizer


class ByteTokenizerTests(unittest.TestCase):
    def test_round_trip_unicode(self):
        tokenizer = ByteTokenizer()
        original = "NEXORA — engineering intelligence 你好"
        self.assertEqual(tokenizer.decode(tokenizer.encode(original)), original)

    def test_rejects_invalid_token_ids(self):
        with self.assertRaises(ValueError):
            ByteTokenizer().decode([999])
        with self.assertRaises(TypeError):
            ByteTokenizer().decode([True])


class NativeModelTests(unittest.TestCase):
    def test_forward_logits_and_loss(self):
        config = NexoraConfig(vocab_size=258, block_size=16, n_layer=2, n_head=2, n_embd=32, dropout=0.0)
        model = NexoraNativeModel(config)
        tokens = torch.randint(0, 258, (2, 12))
        logits, loss = model(tokens, tokens)
        self.assertEqual(tuple(logits.shape), (2, 12, 258))
        self.assertIsNotNone(loss)
        self.assertTrue(torch.isfinite(loss).item())

    def test_rejects_invalid_head_dimension(self):
        with self.assertRaises(ValueError):
            NexoraNativeModel(NexoraConfig(n_embd=31, n_head=2))


if __name__ == "__main__":
    unittest.main()
