# NEXORA Free Phase 4 — corpus audit pipeline

This stage adds a local, fail-closed audit for candidate JSONL records. It does **not** fetch datasets, certify copyright permissions, or authorize model training.

## Approval contract

A record is accepted only when its source exists in `manifests/source_registry.json` and a human has explicitly set:
- `status: "approved"`
- `rights_confirmed: true`
- `approved_revision`: exact pinned dataset revision
- `approved_splits`: explicit split allowlist (for example, `["train"]`)
- `declared_license`: matching the record license
- `coverage`: allowed subject categories

Each input JSONL row must include `text`, `source_id`, `source_revision`, `split`, `license`, and `category`. The audit checks source approval, revision, split, license, text length, basic sensitive-data patterns, category membership, and normalized duplicates.

## Run locally

From `native/`:

```bash
PYTHONPATH=. python -m nexora_native.audit_dataset \
  --input ./datasets/raw/candidate.jsonl \
  --registry ./datasets/manifests/source_registry.json \
  --output ./datasets/approved/nexora-free-prepared.jsonl \
  --report ./datasets/reports/nexora-free-audit.json
```

The command writes no prepared corpus when zero records pass. Reports contain aggregate counts and hashes, not rejected text. Keep raw/prepared datasets private and out of public Git unless redistribution rights are separately verified.

## Current repository state

All candidate sources remain pending or held. No one has approved a source, so the audit is expected to reject all current candidate records. Do not change approval fields merely to make the tool run. Human review must happen first.

A successful audit is still not final corpus approval. Review a bounded sample, verify all provenance and attribution obligations, record privacy/quality sign-off, freeze the corpus hash, and only then set `training_authorized` through a separate human decision. Phase 5 tokenizer training remains blocked until that gate is explicitly completed.
