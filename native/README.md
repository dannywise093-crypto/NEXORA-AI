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

### 3. Train the BPE tokenizer

~~~bash
python -m nexora_native.train_tokenizer \
  --data ./data/prepared-training.jsonl \
  --output ./artifacts/tokenizer.json \
  --vocab-size 16000
~~~

This trains a ByteLevel BPE tokenizer using only the prepared corpus and writes a tokenizer manifest containing its SHA-256 fingerprint and the corpus fingerprint. The actual vocabulary size may be lower than requested if the corpus is too small. A production tokenizer needs a sufficiently large, diverse, reviewed corpus and multilingual/code coverage evaluation.

### 4. Train the Free model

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

The checkpoint embeds the tokenizer JSON and records the corpus hash, optional corpus manifest, seed, device, training settings, token counts, and parameter count. Checkpoints and corpora are git-ignored. Use a suitable cloud GPU for meaningful training; an Android phone is best used to manage the repository and training job, not to train the full Free prototype.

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
3. The data screening rules are basic heuristics; they cannot guarantee removal of all personal data or establish legal rights.
4. The model objective is causal next-token prediction. Instruction tuning, preference optimization, tool use, retrieval, multimodal input, and safety alignment are not implemented.
5. The native runtime can load the tokenizer embedded in a newly produced checkpoint, but no runtime deployment or production checkpoint exists.
6. The Developer Model API is configured for the private native runtime, but remains unavailable until a trained, evaluated checkpoint is deployed. Other chat gateway/specialist inference paths still need a later migration.

## Tests

~~~bash
PYTHONPATH=. python -m unittest discover -s tests -v
~~~

The CI workflow compiles the package and tests tokenizer round-trips, data-rights filtering, deduplication, sensitive-data screening, and model forward/loss behavior.
