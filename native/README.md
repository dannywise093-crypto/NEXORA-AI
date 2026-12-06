# NEXORA Native Model Foundation

This directory contains the first from-scratch model research implementation for NEXORA. It is separate from the production Worker gateway until a trained checkpoint has passed evaluation.

## Included

- A small decoder-only Transformer language-model prototype implemented in PyTorch.
- A deterministic UTF-8 byte tokenizer with 258 IDs: 256 byte values plus BOS and EOS.
- A training loop that initializes weights randomly and trains on a user-supplied JSONL corpus.
- A private FastAPI inference service that loads a locally produced NEXORA checkpoint.
- An authenticated, non-streaming chat-completion endpoint.

The prototype does not use pretrained third-party model weights or hosted model inference APIs.

## Current limitations

1. No trained NEXORA weights are included. The model starts with random weights and will not provide useful assistant answers until trained.
2. The byte tokenizer is a research baseline, not a production BPE or SentencePiece tokenizer. It is inefficient for natural language.
3. The training objective is causal next-token prediction. Instruction tuning, preference optimization, tool use, retrieval, multimodal input, and safety alignment are not implemented.
4. The developer API is wired to call this private FastAPI runtime, but the runtime is not yet deployed or configured. API chat requests intentionally return 503 until a real checkpoint is trained, evaluated, and loaded.
5. The four product tiers are capacity targets, not capability or quality guarantees.

## Model-family plan

The model-family configuration defines a small Free prototype and future scale targets. Medium, High, and Max remain planned until their own checkpoints, compute budgets, and evaluations exist.

| Tier | Prototype/target parameters | Status |
|---|---:|---|
| Free | about 14 million | Training prototype |
| Medium | about 85 million | Planned |
| High | about 250 million | Planned |
| Max | about 900 million | Planned |

These estimates are architecture planning values, not measured checkpoint sizes or performance claims.

## Training corpus

Create a local training.jsonl file. Each line must be a JSON object with a non-empty text field:

~~~json
{"text":"An API is a documented interface that allows software systems to communicate."}
{"text":"A transformer language model predicts the next token from the preceding context."}
~~~

Use only material NEXORA is authorized to train on: original writing, public-domain works, or datasets whose licenses explicitly permit model training. Keep private, personal, confidential, and credential-bearing data out of the corpus. Do not commit corpora or trained checkpoints to this repository.

## Train the Free prototype

Requirements: Python 3.11 or newer and a PyTorch-compatible CPU or GPU.

~~~bash
cd native
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
python -m nexora_native.train --data ./training.jsonl --config ./configs/model-family.json --tier free --steps 2000 --output ./artifacts/nexora-free.pt
~~~

On Windows, activate the environment with .venv/Scripts/activate.

The first run is a pipeline smoke test, not a production training run. Training time depends on hardware and corpus size. The script reports training and validation loss and saves a checkpoint with its configuration and training metadata.

## Run the private inference prototype

After training:

~~~bash
export NEXORA_FREE_CHECKPOINT=./artifacts/nexora-free.pt
export NEXORA_RUNTIME_TOKEN='replace-with-a-long-random-secret'
uvicorn nexora_native.serve:app --host 127.0.0.1 --port 8090
~~~

Health check:

~~~bash
curl http://127.0.0.1:8090/health
~~~

Chat request:

~~~bash
curl http://127.0.0.1:8090/v1/chat/completions \
  -H "Authorization: Bearer $NEXORA_RUNTIME_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"model":"nexora-free","messages":[{"role":"user","content":"Explain an API."}],"max_tokens":64}'
~~~

This uses a simple role-text prompt template. The model is not instruction-tuned; output quality is not expected to be useful until it has been trained, instruction-tuned, and evaluated.

## Tests

~~~bash
python -m unittest discover -s tests -v
~~~

## Engineering gates

1. Establish a licensed, documented training corpus and data-filtering pipeline.
2. Train the Free prototype on suitable GPU hardware; record hardware, dataset version, seed, and metrics.
3. Replace the byte baseline with a trained subword tokenizer.
4. Evaluate held-out perplexity, factuality, coding, reasoning, safety, memorization, and prompt-injection resistance.
5. Only after evaluation, deploy the native runtime behind a private service URL and route the NEXORA API to that service. Keep higher tiers disabled until their own artifacts and evaluations exist.
