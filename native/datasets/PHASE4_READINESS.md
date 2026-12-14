# Phase 4 readiness gate

`nexora_native.check_phase4_readiness` is a read-only final readiness check for the NEXORA Free dataset-governance phase.

## Two distinct approval stages

- **Human source review:** `source_registry.json` records the user's human review of each candidate source. The existing review records, reviewer, dates, revisions, splits, attribution notes, and evidence are preserved.
- **Ingestion clearance:** `dataset_manifest.json` records whether a reviewed source is cleared for actual corpus ingestion. A source can have a completed human review and still remain on hold where item-level rights, upstream rights, provenance, privacy, or benchmark conditions remain unresolved.
- **Corpus approval and training authorization:** Source review does not approve the prepared corpus and does not authorize tokenizer or model training.

The manifest now mirrors the human-review record in a separate `human_review` object for audit visibility. Existing `decision` and `rights_confirmed` values are retained as ingestion-clearance controls. No historical hold was converted into an approval.

## Run

From `native/`:

```bash
PYTHONPATH=. python -m nexora_native.check_phase4_readiness \
  --manifest ./datasets/manifests/dataset_manifest.json \
  --registry ./datasets/manifests/source_registry.json \
  --repo-root .
```

Exit code is 0 only when all gates pass; otherwise it prints a JSON report and exits 1.

## Checks

- Both files identify NEXORA Free Phase 4.
- Source IDs match between the manifest and registry.
- Human review records are complete and reported separately from ingestion-cleared sources.
- Every source counted as ingestion-approved has matching license, revision, split, decision, and rights evidence.
- Every coverage target has at least one ingestion-cleared source.
- Rights, privacy, quality, and final corpus approvals are explicitly approved.
- The prepared corpus exists within the repository root, its SHA-256 matches the manifest, and its non-empty JSONL record count matches.
- Training authorization is explicitly true.

The checker is read-only. It cannot make legal or privacy decisions, approve a corpus, or grant training authorization. Raw and prepared datasets should remain private and must not be committed to the public repository unless redistribution rights are independently confirmed.

## Current state

All four sources have human review approvals recorded in the source registry. Their separate ingestion decisions in the manifest remain on hold; those historical decisions and the manifest's `rights_confirmed: false` values are preserved. Corpus approvals remain incomplete, no prepared corpus artifact is registered, and `training_authorized` remains false. Phase 5 tokenizer training therefore remains blocked.
