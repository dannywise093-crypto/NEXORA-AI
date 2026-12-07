# Phase 4 readiness gate

`nexora_native.check_phase4_readiness` is a read-only final readiness check for the NEXORA Free dataset-governance phase.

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
- Every source counted as approved has human approval, rights confirmation, pinned revision, approved splits, recorded attribution, matching manifest decision, and matching license.
- Every coverage target has at least one approved source.
- Rights, privacy, quality, and final corpus approvals are explicitly approved.
- The prepared corpus exists within the repository root, its SHA-256 matches the manifest, and its non-empty JSONL record count matches.
- Training authorization is explicitly true.

The script does not write or modify any manifest, source decision, corpus, or authorization. It cannot make legal or privacy decisions. Raw and prepared datasets should remain private and must not be committed to the public repository unless redistribution rights are independently confirmed.

## Current state

The current source registry and dataset manifest still have pending/held sources, no approved corpus artifact, and `training_authorized: false`. The readiness gate is therefore expected to fail until responsible humans complete source, privacy, quality, and final corpus reviews. Phase 5 tokenizer training remains blocked.
