# NEXORA Free — Phase 4: Training Corpus

**Scope:** NEXORA Free only. Medium, High, and Max are out of scope.

Phase 4 prepares and approves a diverse, auditable pretraining corpus. It does not train tokenizer or model weights.

## Required record format

Store source material as JSONL, one JSON object per line:

```json
{"text":"A sufficiently complete training document...","source_id":"unique-source-or-document-id","license":"CC-BY-4.0","rights_confirmed":true,"source_url":"https://example.org/source","attribution":"Required attribution"}
```

The current native corpus-preparation pipeline accepts only these license identifiers:
- `CC0-1.0`
- `CC-BY-4.0`
- `PUBLIC-DOMAIN`
- `EXPLICIT-TRAINING-PERMISSION`

**Important:** A dataset being publicly downloadable, open access, or available on the web does not establish permission for model training. Do not set `rights_confirmed=true` until the exact dataset version, license terms, attribution obligations, and any additional restrictions have been reviewed and recorded. If terms are unclear, exclude the source.

## Corpus domains

Build a balanced corpus across:
1. General knowledge and explanatory prose
2. Mathematics and quantitative reasoning
3. Natural sciences
4. Programming and software engineering
5. Engineering and technical documentation
6. Research methods and analytical writing
7. Instruction following and task-oriented prose
8. Multilingual material, subject to language-specific rights review
9. Public-domain literature and historical texts
10. Safety, privacy, and responsible-use material

Avoid relying on one domain or one source. Track language, domain, source, version, document count, and token estimate for every source.

## Required approval workflow

1. Register each candidate in `manifests/dataset_manifest.json`.
2. Review the exact source and license; save a copy or stable reference to the license evidence.
3. Record provenance, attribution, version/date, collection method, and exclusions.
4. Obtain human approval; only then mark a source `approved`.
5. Collect permitted documents into `datasets/raw/` using the JSONL record format.
6. Run the existing native preparation pipeline to deduplicate, screen, and create the prepared corpus and hash manifest.
7. Review the prepared corpus and manifest before Phase 4 can be marked complete.

## Commands

From the repository root, after permitted source records have been collected:

```bash
python -m nexora_native.dataset \
  --input training/datasets/raw/nexora-free-candidate.jsonl \
  --output training/datasets/processed/nexora-free-prepared.jsonl \
  --manifest training/manifests/nexora-free-prepared.manifest.json
```

The native module may require running from the `native/` directory or setting the Python path according to the repository's native package setup.

## Directory policy

- `datasets/raw/`: collected source records; do not commit large or restricted source dumps.
- `datasets/processed/`: generated, filtered corpus artifacts; keep large artifacts out of Git unless intentionally approved.
- `manifests/`: source registry, license evidence references, approvals, and content hashes.
- Never commit secrets, personal data, private communications, or material whose training rights are uncertain.

## Exit criteria

Phase 4 is complete only when the corpus is diverse and quality-reviewed, all included sources have verified training rights and attribution, the preparation pipeline passes, and a human-approved manifest records source versions, license evidence, counts, and hashes. No model training starts before this gate is met.
