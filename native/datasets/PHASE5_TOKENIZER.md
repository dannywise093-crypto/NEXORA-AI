# NEXORA Free Phase 5 — Tokenizer training

Phase 5 is gated by the **read-only Phase 4 readiness report**. The trainer refuses to run unless the report is the recognized NEXORA Free Phase 4 format and both `phase4_complete` and `training_authorized` are explicitly true. It does not create or modify approvals.

## 1. Run the Phase 4 gate

From the `native/` directory, using the actual prepared corpus and the manifest/registry paths approved for that run:

```bash
PYTHONPATH=. python -m nexora_native.check_phase4_readiness \
  --manifest ./datasets/manifests/dataset_manifest.json \
  --registry ./datasets/manifests/source_registry.json \
  --repo-root .
```

Save the JSON output to a file such as `./artifacts/phase4-readiness.json`. Continue only when the command exits successfully and its report says both `phase4_complete: true` and `training_authorized: true`.

## 2. Train the tokenizer

```bash
python -m nexora_native.train_tokenizer \
  --data ./data/prepared-training.jsonl \
  --readiness-report ./artifacts/phase4-readiness.json \
  --output ./artifacts/tokenizer.json \
  --vocab-size 16000 \
  --min-frequency 2
```

The trainer validates every selected JSONL record before invoking BPE training, rejects malformed JSON, missing/blank text, invalid UTF-8, and empty corpora, and refuses non-positive limits. It writes a sibling `tokenizer.manifest.json` containing the tokenizer and corpus SHA-256 hashes, readiness-report hash, actual record count used, tokenizer type, vocabulary size, special-token IDs, and training parameters.

## Data handling and integrity

- Keep raw and prepared corpora in private storage. Do not commit them to a public repository.
- Keep the readiness report with the private run artifacts; it contains governance status.
- Preserve the exact corpus and report used for training so the hashes can be independently checked.
- A passing readiness report is evidence that the Phase 4 checker passed at report-generation time; it is not a legal opinion or a guarantee that source terms were interpreted correctly.
- The tokenizer artifact is not a language model. Phase 6 must not begin until this tokenizer is trained on the approved corpus and its manifest and round-trip behavior have been validated.

## Tests

From `native/`:

```bash
PYTHONPATH=. python -m unittest tests.test_train_tokenizer -v
```

The tests cover fail-closed readiness gating, report-format validation, malformed/empty corpus rejection, and reproducibility metadata. They must be run in the repository's configured Python environment before this change is considered verified.
