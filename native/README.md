# NEXORA Native Model Foundation

This directory contains NEXORA's from-scratch language-model research implementation. It remains separate from production chat until a trained checkpoint has passed independent evaluation.

## Phase 2: prepare a rights-reviewed source corpus

Each input JSONL record must contain:
- `text`: training text.
- `source_id`: stable source identifier.
- `license`: `CC0-1.0`, `CC-BY-4.0`, `PUBLIC-DOMAIN`, or `EXPLICIT-TRAINING-PERMISSION`.
- `rights_confirmed`: boolean `true`, set only after checking the actual terms and permissions.
- Optional `source_url` and `attribution`.

Example only; use text you created or are authorized to use:
~~~json
{"text":"A transformer language model predicts the next token from its preceding context. This is an original example sentence for the data pipeline.","source_id":"nexora-original-example-001","license":"EXPLICIT-TRAINING-PERMISSION","rights_confirmed":true,"attribution":"NEXORA original"}
~~~

A license label is not proof of ownership or permission. Do not use scraped books, private conversations, confidential files, credentials, personal data, or material whose terms do not clearly permit model training.

Prepare the corpus:
~~~bash
cd native
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
python -m nexora_native.dataset \
  --input ./raw-training.jsonl \
  --output ./data/prepared-training.jsonl \
  --manifest ./data/corpus-manifest.json
~~~

The preparation pipeline fails closed for unknown rights, requires a source ID and explicit rights confirmation, removes normalized exact duplicates, applies length bounds, and screens for common personal-data/credential patterns. Rejected text is not copied into reports. Automated screening is imperfect; keep corpora and manifests private unless publication is authorized.

## Phase 4: corpus audit and human approval

Run the aggregate-only audit. It reports counts and distributions, never source text:
~~~bash
python -m nexora_native.audit_corpus \
  --data ./data/prepared-training.jsonl \
  --output ./data/corpus-audit.json \
  --min-documents 1000 \
  --min-sources 10
~~~

The initial minimums are safeguards, not proof that a corpus is sufficiently large, representative, or diverse. Review source distribution, script counts, duplicates, document lengths, rights, privacy, attribution, and content quality. The audit must pass its basic quality gate.

After a real human review, create a private `approval-record.json`. Replace every placeholder with actual values; this example is not an approval:
~~~json
{
  "corpus_sha256": "<SHA256 of prepared-training.jsonl>",
  "audit_report_sha256": "<SHA256 of corpus-audit.json>",
  "reviewer": "<reviewer identity>",
  "reviewed_at": "<ISO-8601 timestamp>",
  "approved": true,
  "rights_reviewed": true,
  "privacy_reviewed": true,
  "quality_reviewed": true,
  "attribution_reviewed": true
}
~~~

Generate the two hashes locally, for example with `sha256sum`. The trainer checks that the hashes match the exact corpus and audit report and refuses to start unless the four review confirmations, approval flag, reviewer identity, and timestamp are present. Do not fabricate review details. The automated checks cannot establish legal permission or guarantee that personal data is absent.

## Phase 4: train the NEXORA tokenizer

Only after the corpus has passed review:
~~~bash
python -m nexora_native.train_tokenizer \
  --data ./data/prepared-training.jsonl \
  --output ./artifacts/tokenizer.json \
  --vocab-size 16000
~~~

This trains ByteLevel BPE from the prepared corpus and writes a tokenizer manifest with tokenizer and corpus SHA-256 fingerprints. The actual vocabulary may be smaller than requested if the corpus is too small. Evaluate multilingual and code coverage before treating it as production-ready.

## Phase 3: train the NEXORA Free base model

Training now requires the audit and human approval files:
~~~bash
python -m nexora_native.train \
  --data ./data/prepared-training.jsonl \
  --corpus-manifest ./data/corpus-manifest.json \
  --audit-report ./data/corpus-audit.json \
  --approval-record ./data/approval-record.json \
  --tokenizer-type bpe-bytelevel \
  --tokenizer-file ./artifacts/tokenizer.json \
  --config ./configs/model-family.json \
  --tier free \
  --steps 2000 \
  --output ./artifacts/nexora-free.pt
~~~

The trainer uses document-level train/validation splitting, logs loss and perplexity, and saves the best validation checkpoint with corpus, audit, approval, tokenizer, and training metadata. Use a suitable cloud GPU for meaningful training. An Android phone is best used to manage the repository and training job, not to train the full prototype.

## Independent held-out evaluation

Prepare a separate rights-reviewed evaluation corpus. It must not be used to train the tokenizer or model:
~~~bash
python -m nexora_native.evaluate \
  --checkpoint ./artifacts/nexora-free.pt \
  --data ./data/held-out-evaluation.jsonl \
  --output ./artifacts/nexora-free-evaluation.json
~~~

Perplexity measures next-token prediction; it does not establish instruction following, reasoning, factuality, or safety. The held-out set must be distinct from training and tokenizer-development data.

## Model-family plan

| Tier | Approximate architecture target | Status |
|---|---:|---|
| Free | 14M parameters | Training prototype |
| Medium | 85M parameters | Planned |
| High | 250M parameters | Planned |
| Max | 900M parameters | Planned |

These are architecture estimates, not measured checkpoint sizes or capability guarantees. Higher tiers remain disabled until independently trained and evaluated.

## Current limitations

1. No approved corpus, trained tokenizer artifact, or trained NEXORA weights have been supplied or created.
2. The Phase 4 audit uses aggregate heuristics; it cannot prove legal rights, remove all personal data, or establish representative language/domain coverage.
3. Human approval is an explicit process gate, not an automated legal determination.
4. The model objective is causal next-token prediction. Instruction tuning, preference optimization, tool use, retrieval, multimodal input, and safety alignment remain future work.
5. The private runtime and Developer Model API remain unavailable until a trained, evaluated checkpoint is deployed. Other chat gateway/specialist inference paths still need migration.

## Tests

~~~bash
PYTHONPATH=. python -m unittest discover -s tests -v
~~~

Tests cover tokenizer round-trips, rights filtering, deduplication, sensitive-data screening, document-level splitting, held-out evaluation, model forward/loss behavior, corpus auditing, and approval hash binding.
