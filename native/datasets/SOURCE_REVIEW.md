# NEXORA Free — Phase 4 candidate source review

This is a research shortlist, not an approved training-data list. Repository metadata and dataset-card declarations are leads; they are not independent legal clearance. All entries remain blocked from ingestion until the listed checks are completed by a human reviewer.

## Initial candidates

| Source | Declared license | Intended coverage | Current decision |
|---|---|---|---|
| [US Public Domain Newspapers](https://huggingface.co/datasets/PleIAs/US-PD-Newspapers) | CC0-1.0 | Historical/general English | Pending item-level public-domain and privacy review |
| [MBPP](https://huggingface.co/datasets/google-research-datasets/mbpp) | CC-BY-4.0 | Python/programming | Pending scope, upstream provenance, attribution, and benchmark review |
| [NVIDIA OpenMathReasoning](https://huggingface.co/datasets/nvidia/OpenMathReasoning) | CC-BY-4.0 | Mathematics/reasoning | Hold: problems are sourced from AoPS forums; upstream rights must be established |
| [HPLT 2.0 Cleaned](https://huggingface.co/datasets/HPLT/HPLT2.0_cleaned) | CC0-1.0 | Multilingual text | Hold: superseded release; web-crawl provenance and item-level rights need review |

## Required approval sequence

1. Pin the exact dataset revision (commit SHA) and archive the dataset card and license text.
2. Verify the license at the original source, not only a hosting-platform tag.
3. Verify upstream rights for included material, including embedded third-party content.
4. Record attribution and notice obligations.
5. Screen for personal/sensitive data, unsafe material, duplicates, and low-quality records.
6. Approve only a bounded, documented subset and record reviewer, date, evidence, and decision.
7. Keep raw and prepared corpora private unless redistribution rights are separately confirmed.

## Current gate

- No candidate is approved.
- `rights_confirmed` remains false for every candidate.
- No raw training records have been ingested.
- `training_authorized` remains false.
- Phase 4 remains in progress.
