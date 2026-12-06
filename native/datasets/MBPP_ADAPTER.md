# MBPP adapter — NEXORA Free Phase 4

The adapter converts a local JSONL export of the Google Research MBPP dataset into the NEXORA Phase 4 audit format. It never downloads data and never approves rights.

## Source split boundaries

The upstream Google Research MBPP README documents these task-ID ranges:
- Prompt pool: 1–10 — excluded from training.
- Test: 11–510 — held out; never emitted by this adapter.
- Validation: 511–600 — emitted only when the registry explicitly approves validation.
- Train: 601–974 — emitted only when the registry explicitly approves train.

The task-ID boundaries are intentional safeguards against evaluation contamination. Do not merge the test split into training or use it for tokenizer/model training.

## Required human approval

The MBPP source entry in the Phase 4 registry must explicitly contain:
- `status: "approved"`
- `rights_confirmed: true`
- `approved_revision` matching the exact pinned revision supplied to the command
- `approved_splits: ["train", "validation"]` (or an explicit superset)
- `declared_license: "CC-BY-4.0"`
- `attribution_requirements` describing the human-reviewed attribution and notice obligations

The current main-branch registry does not satisfy this contract. Do not edit it to approved until the human rights/provenance review is complete.

## Run after approval

From `native/`:

```bash
PYTHONPATH=. python -m nexora_native.import_mbpp \
  --input ./datasets/raw/mbpp.jsonl \
  --registry ./datasets/manifests/source_registry.json \
  --revision 4bb6404fdc6cacfda99d4ac4205087b89d32030c \
  --output ./datasets/raw/mbpp-nexora-candidate.jsonl
```

Then run the Phase 4 audit pipeline against the normalized output. Keep raw and normalized datasets private and out of public Git unless redistribution permission is separately verified.

## Attribution and caveats

The dataset card declares CC-BY-4.0 and describes approximately one thousand crowd-sourced Python problems. The original repository documents the task-ID split boundaries and links the 2021 Program Synthesis with Large Language Models paper. A human must still verify that the license applies to every included problem, solution, test, and annotation, and determine exact attribution/notice wording. Benchmark popularity also creates contamination risk; keep the original test tasks untouched for evaluation.

A successful adapter run or automated audit is not legal clearance, final corpus approval, or authorization to start Phase 5.
