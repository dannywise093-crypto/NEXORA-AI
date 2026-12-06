# NEXORA Free — Phase 4 Dataset Preparation & Approval

**Status: IN PROGRESS — no dataset is approved for training yet.**

This directory is the controlled intake area for the first independently trained NEXORA model: **NEXORA Free**. Medium, High, and Max are out of scope.

## Acceptance gates

A source may enter the approved corpus only after all of these are recorded:

1. Exact source identity and stable `source_id`.
2. Original source URL or an internal provenance record.
3. Applicable license/version and the exact terms reviewed.
4. Evidence that the terms permit machine-learning/model training and any required redistribution or transformation.
5. Attribution and notice obligations.
6. Human reviewer, review date, and approval decision.
7. Privacy, personal-data, confidentiality, and quality review.

A license name by itself is not proof that training is permitted. Do not mark `rights_confirmed: true` until a human has checked the actual source and terms. Unknown or ambiguous rights stay excluded.

## Coverage plan

Build balanced, quality-reviewed coverage across:

- General language and factual exposition
- Mathematics and step-by-step problem solving
- Natural sciences
- Programming, algorithms, and software engineering
- Engineering and technical documentation
- Research literacy, evidence evaluation, and source attribution
- Instruction following and structured output
- Multilingual text (with language-specific quality checks)
- Everyday dialogue and explanation
- Safety, privacy, and responsible-use examples

Do not treat web-scraped pages, search snippets, books, private conversations, confidential files, or third-party repository content as automatically usable. Do not include credentials, personal contact details, or sensitive personal data.

## Directory contract

- `raw/`: immutable source records awaiting review.
- `approved/`: records that passed rights and quality review; never commit private or restricted source text.
- `manifests/dataset_manifest.json`: source-level provenance and approval register.
- `reports/`: aggregate validation reports without rejected text.

Prepared JSONL must use the schema consumed by `nexora_native.dataset`. Keep raw and prepared corpora out of public Git unless each source is explicitly approved for publication.

## Current decision

The manifest starts with zero approved sources. This is intentional: no rights have been verified in this Phase 4 work session. The pipeline must fail closed rather than manufacture permission or silently treat a dataset as public domain.

## Next actions

1. Identify candidate sources and capture exact license/version evidence in the manifest.
2. Have a human review each candidate and set its approval fields.
3. Assemble records only from approved sources.
4. Run the existing preparation pipeline and inspect counts, hashes, and quality samples.
5. Approve the final corpus version and freeze its manifest before Phase 5 tokenizer training.
