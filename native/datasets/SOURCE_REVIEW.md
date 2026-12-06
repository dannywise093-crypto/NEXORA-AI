# NEXORA Free — Phase 4 source review (pinned snapshot)

Reviewed against the dataset cards and Hub metadata on 2026-12-06. These are research findings, not legal approval. Each SHA below pins the reviewed repository revision; re-check the card and terms before downloading because upstream terms and contents can change.

| Candidate | Pinned revision | Declared license | Finding | Decision |
|---|---|---|---|---|
| [US Public Domain Newspapers](https://huggingface.co/datasets/PleIAs/US-PD-Newspapers/tree/39dc0a2a0113609fdcc2f865a25a6d8bafd1f5e6) | `39dc0a2a0113609fdcc2f865a25a6d8bafd1f5e6` | CC0-1.0 | Card says Library of Congress Chronicling America OCR materials are public domain and intended for LLM training, but quotes LOC's warning that users must determine item-level rights and restrictions. | Pending item-level rights, privacy, OCR, and suitability review |
| [MBPP](https://huggingface.co/datasets/google-research-datasets/mbpp/tree/4bb6404fdc6cacfda99d4ac4205087b89d32030c) | `4bb6404fdc6cacfda99d4ac4205087b89d32030c` | CC-BY-4.0 | Google Research card says tasks were manually created through internal crowdsourcing and provides CC-BY attribution/citation. Small code benchmark with separate splits. | Best bounded programming candidate; verify attribution and use training split only |
| [NVIDIA OpenMathReasoning](https://huggingface.co/datasets/nvidia/OpenMathReasoning/tree/d3d08664755704f422af97d43a7ff0ded4bd95df) | `d3d08664755704f422af97d43a7ff0ded4bd95df` | CC-BY-4.0 | NVIDIA says training/evaluation use is intended, but the card identifies AoPS forum-sourced problems and generated solution fields. | Hold until upstream problem rights and license scope are established; dataset is also very large |
| [HPLT 2.0 Cleaned](https://huggingface.co/datasets/HPLT/HPLT2.0_cleaned/tree/d1324a5283f762ee62c2a5c81de08fc6450ea540) | `d1324a5283f762ee62c2a5c81de08fc6450ea540` | CC0-1.0 tag | Card explicitly says HPLT does not own the underlying text; CC0 applies to dataset packaging only. It is web-crawled and superseded by HPLT 3.0. | Exclude from ingestion unless source-level rights are separately established |

## Recommended bounded review order

1. **MBPP training split** — smallest, clearly described source; preserve validation/test/prompt splits separately and never put test examples into training.
2. **A small, item-verified newspaper sample** — only after checking item-level public-domain status and OCR/privacy quality.
3. **OpenMathReasoning** — remain on hold until rights in underlying AoPS problem statements are established; do not download the full corpus as the first step.
4. **HPLT 2.0** — do not ingest on the strength of the CC0 tag; its own card says CC0 covers packaging, not underlying text.

## Phase 4 gate

- No dataset is approved.
- `rights_confirmed` remains false for every source.
- No raw corpus records have been ingested.
- The MBPP test split and any future held-out evaluation set must remain outside tokenizer and model training.
- `training_authorized` remains false.
- Next action after human source approval: download only bounded approved splits into private storage, run the existing JSONL preparation pipeline, then conduct privacy, quality, deduplication, language-balance, and contamination audits.
