"""Train and fingerprint the NEXORA Free BPE tokenizer after Phase 4 approval."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

from .tokenizer import BPETokenizer


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _load_readiness_report(path: Path) -> dict[str, Any]:
    try:
        report = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Cannot read Phase 4 readiness report: {exc}") from exc
    if not isinstance(report, dict):
        raise ValueError("Phase 4 readiness report must be a JSON object")
    if report.get("format") != "nexora-free-phase4-readiness-v1":
        raise ValueError("Unrecognized Phase 4 readiness report format")
    if report.get("model_id") != "nexora-free" or report.get("phase") != 4:
        raise ValueError("Readiness report is not for NEXORA Free Phase 4")
    if report.get("phase4_complete") is not True or report.get("training_authorized") is not True:
        blockers = report.get("blockers", [])
        detail = "; ".join(str(item) for item in blockers) if isinstance(blockers, list) else ""
        raise ValueError("Phase 4 is not complete and training-authorized" + (f": {detail}" if detail else ""))
    return report


def _validate_corpus(path: Path, limit: int | None) -> int:
    if not path.is_file():
        raise ValueError(f"Training corpus does not exist: {path}")
    count = 0
    try:
        with path.open("r", encoding="utf-8") as stream:
            for line_number, line in enumerate(stream, start=1):
                if not line.strip():
                    continue
                try:
                    row = json.loads(line)
                except json.JSONDecodeError as exc:
                    raise ValueError(f"Invalid JSON on corpus line {line_number}: {exc.msg}") from exc
                value = row.get("text") if isinstance(row, dict) else None
                if not isinstance(value, str) or not value.strip():
                    raise ValueError(f"Corpus line {line_number} must contain non-empty string field 'text'")
                count += 1
                if limit is not None and count >= limit:
                    break
    except UnicodeDecodeError as exc:
        raise ValueError(f"Training corpus is not valid UTF-8: {exc}") from exc
    if count == 0:
        raise ValueError("Training corpus contains no usable records")
    return count


def train(args: argparse.Namespace) -> dict[str, Any]:
    _load_readiness_report(args.readiness_report)
    if args.vocab_size < 512:
        raise ValueError("--vocab-size must be at least 512")
    if args.min_frequency < 1:
        raise ValueError("--min-frequency must be at least 1")
    if args.limit is not None and args.limit < 1:
        raise ValueError("--limit must be positive")
    corpus = args.data.resolve()
    output = args.output.resolve()
    if corpus == output or corpus == output.with_suffix(".manifest.json"):
        raise ValueError("Tokenizer output must not overwrite the training corpus")
    record_count = _validate_corpus(corpus, args.limit)
    tokenizer = BPETokenizer.train(corpus, output, args.vocab_size, args.min_frequency, args.limit)
    manifest = {
        "format": "nexora-tokenizer-manifest-v2",
        "model_id": "nexora-free",
        "phase": 5,
        "type": tokenizer.tokenizer_type,
        "vocab_size": tokenizer.vocab_size,
        "requested_vocab_size": args.vocab_size,
        "min_frequency": args.min_frequency,
        "record_count_used": record_count,
        "limit": args.limit,
        "bos_token_id": tokenizer.bos_token_id,
        "eos_token_id": tokenizer.eos_token_id,
        "tokenizer_sha256": _sha256(output),
        "training_corpus_sha256": _sha256(corpus),
        "readiness_report_sha256": _sha256(args.readiness_report.resolve()),
    }
    manifest_path = output.with_suffix(".manifest.json")
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\\n", encoding="utf-8")
    return manifest


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Train the NEXORA Free ByteLevel BPE tokenizer.")
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--readiness-report", type=Path, required=True,
                        help="JSON report emitted by check_phase4_readiness; must authorize training.")
    parser.add_argument("--output", type=Path, default=Path("artifacts/tokenizer.json"))
    parser.add_argument("--vocab-size", type=int, default=16000)
    parser.add_argument("--min-frequency", type=int, default=2)
    parser.add_argument("--limit", type=int, default=None)
    args = parser.parse_args(argv)
    print(json.dumps(train(args), indent=2))


if __name__ == "__main__":
    main()
