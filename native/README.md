# NEXORA Native Model Foundation

This directory contains NEXORA's from-scratch language-model research implementation and Phase 2 data/tokenizer pipeline. It remains separate from production chat until a trained checkpoint has passed evaluation.

## Phase 2: prepare data and train the tokenizer

### 1. Create a source JSONL file

Each line must be a JSON object with:
- `text`: the training text.
- `source_id`: stable identifier for the source.
- `license`: one of `CC0-1.0`, `CC-BY-4.0`, `PUBLIC-DOMAIN`, or `EXPLICIT-TRAINING-PERMISSION`.
- `rights_confirmed`: boolean `true`, confirming that NEXORA has checked the license and has permission to use this material for model training.
- Optional `source_url` and `attribution` fields.

Example (use only text you created or are authorized to use):
~~~json
{"text":"A transformer language model predicts the next token from its preceding context. This is an original example sentence for the data pipeline.","source_id":"nexora-original-example-001","license":"EXPLICIT-TRAINING-PERMISSION","rights_confirmed":true,"attribution":"NEXORA original"}
~~~

A license label is not proof of ownership or permission. A human reviewer must verify the actual source terms and attribution obligations. Do not use scraped books, private conversations, confidential files, credentials, personal data, or material whose terms do not clearly permit model training.

### 2. Prepare and audit the corpus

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

The pipeline fails closed for unknown rights, requires a source identifier and explicit rights confirmation, removes normalized exact duplicates, applies length bounds, and screens for common personal-data/credential patterns. Rejected text is not written to the report. Automated screening is imperfect and is not a substitute for human review. Keep all corpora and manifests local/private unless you have permission to publish them.

### 3. Phase 4: audit the prepared corpus and obtain human approval\n\nRun the aggregate-only audit (it never writes source text into the report):\n\n~~~bash\npython -m nexora_native.audit_corpus \\\n  --data ./data/prepared-training.jsonl \\\n  --output ./data/corpus-audit.json \\\n  --min-documents 1000 \\\n  --min-sources 10\n~~~\n\nThe default minimums are initial safeguards, not proof of sufficient scale or diversity. Review the source distribution, script counts, duplicates, document lengths, source rights, privacy, attribution, and content quality manually. The audit report must pass its basic quality gate. Create a private `approval-record.json` only after a real human review; do not copy this example as approval:\n\n~~~json\n{\n  "corpus_sha256": "<SHA256 of prepared-training.jsonl>",\n  "audit_report_sha256": "<SHA256 of corpus-audit.json>",\n  "reviewer": "<reviewer identity>",\n  "reviewed_at": "<ISO-8601 timestamp>",\n  "approved": true,\n  "rights_reviewed": true,\n  "privacy_reviewed": true,\n  "quality_reviewed": true,\n  "attribution_reviewed": true\n}\n~~~\n\nTraining checks that both hashes match the exact corpus and audit report, and refuses to start without all four review confirmations and an identified reviewer. Keep approval records private if they contain reviewer identity. Automated checks cannot establish legal permission or guarantee that personal data is absent.\n\n### 4. Train the BPE tokenizer

~~~bash
python -m nexora_native.train_tokenizer \
  --data ./data/prepared-training.jsonl \
  --output ./artifacts/tokenizer.json \
  --vocab-size 16000
~~~

This trains a ByteLevel BPE tokenizer using only the prepared corpus and writes a tokenizer manifest containing its SHA-256 fingerprint and the corpus fingerprint. The actual vocabulary size may be lower than requested if the corpus is too small. A production tokenizer needs a sufficiently large, diverse, reviewed corpus and multilingual/code coverage evaluation.

### 5. Phase 3: train the NEXORA Free base model

~~~bash
python -m nexora_native.train \
  --data ./data/prepared-training.jsonl \
  --corpus-manifest ./data/corpus-manifest.json \
  --tokenizer-type bpe-bytelevel \
  --tokenizer-file ./artifacts/tokenizer.json \
  --config ./configs/model-family.json \
  --tier free \
  --steps 2000 \
  --output ./artifacts/nexora-free.pt
~~~

The trainer splits at the document level (rather than randomly splitting one flattened token stream), logs train/validation loss and perplexity, and saves the best validation checkpoint. The checkpoint embeds tokenizer JSON and records corpus hashes, settings, and token counts. Checkpoints, metrics, and corpora are git-ignored. Use a suitable cloud GPU for meaningful training; an Android phone is best used to manage the repository and training job, not to train the full Free prototype.\n\n### 6. Evaluate on a separate held-out corpus\n\nPrepare a separate JSONL evaluation file using the same rights-review and preparation process, but do not use it to train the tokenizer or model. Then run:\n\n~~~bash\npython -m nexora_native.evaluate \\\n  --checkpoint ./artifacts/nexora-free.pt \\\n  --data ./data/held-out-evaluation.jsonl \\\n  --output ./artifacts/nexora-free-evaluation.json\n~~~\n\nThe evaluator reports held-out next-token loss and perplexity with hashes for the checkpoint and evaluation corpus. Perplexity is a language-modeling metric; it does not establish instruction following, reasoning, factuality, or safety. The held-out set must be distinct from training and tokenizer-development data.

## Model-family plan

| Tier | Approximate architecture target | Status |
|---|---:|---|
| Free | 14M parameters | Training prototype |
| Medium | 85M parameters | Planned |
| High | 250M parameters | Planned |
| Max | 900M parameters | Planned |

These are architecture planning estimates, not measured checkpoint sizes or capability guarantees. Higher tiers remain disabled until independently trained and evaluated.

## Current limitations

1. No trained NEXORA model weights or tokenizer artifact are committed.
2. The BPE tokenizer implementation is ready, but it has not yet been trained on an approved corpus.
3. The data screening rules and Phase 4 aggregate audit are basic safeguards; they cannot guarantee removal of all personal data, establish legal rights, or prove representative language/domain coverage.
4. The model objective is causal next-token prediction. Instruction tuning, preference optimization, tool use, retrieval, multimodal input, and safety alignment are not implemented. Phase 3 supplies a reproducible training loop and held-out perplexity evaluator, but does not supply a real dataset, trained tokenizer, or trained checkpoint.
5. The native runtime can load the tokenizer embedded in a newly produced checkpoint, but no runtime deployment or production checkpoint exists.
6. The Developer Model API is configured for the private native runtime, but remains unavailable until a trained, evaluated checkpoint is deployed. Other chat gateway/specialist inference paths still need a later migration.

## Tests

~~~bash
PYTHONPATH=. python -m unittest discover -s tests -v
~~~

The CI workflow compiles the package and tests tokenizer round-trips, data-rights filtering, deduplication, sensitive-data screening, document-level train/validation splitting, held-out evaluation, and model forward/loss behavior.
