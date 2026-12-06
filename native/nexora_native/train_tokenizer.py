"""Train and fingerprint a BPE tokenizer from a prepared corpus."""
import argparse
import hashlib
import json
from pathlib import Path
from .tokenizer import BPETokenizer

def main():
    parser = argparse.ArgumentParser(description="Train the NEXORA ByteLevel BPE tokenizer.")
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=Path("artifacts/tokenizer.json"))
    parser.add_argument("--vocab-size", type=int, default=16000)
    parser.add_argument("--min-frequency", type=int, default=2)
    parser.add_argument("--limit", type=int, default=None)
    args = parser.parse_args()
    tokenizer = BPETokenizer.train(args.data, args.output, args.vocab_size, args.min_frequency, args.limit)
    manifest = {
        "format": "nexora-tokenizer-manifest-v1",
        "type": tokenizer.tokenizer_type,
        "vocab_size": tokenizer.vocab_size,
        "bos_token_id": tokenizer.bos_token_id,
        "eos_token_id": tokenizer.eos_token_id,
        "tokenizer_sha256": hashlib.sha256(args.output.read_bytes()).hexdigest(),
        "training_corpus_sha256": hashlib.sha256(args.data.read_bytes()).hexdigest(),
    }
    args.output.with_suffix(".manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))

if __name__ == "__main__":
    main()
