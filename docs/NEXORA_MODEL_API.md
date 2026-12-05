# NEXORA Model API

NEXORA's developer API exposes NEXORA model identities and sends inference requests only to the private NEXORA native model-runtime service. It does not select, call, or fall back to third-party model providers.

## NEXORA model catalogue

| Public model ID | Tier | Availability in this build |
|---|---|---|
| `nexora-free` | Free | API route enabled; native weights/runtime still required |
| `nexora-medium` | Medium | Reserved; disabled pending its native model and evaluation |
| `nexora-high` | High | Reserved; disabled pending its native model and evaluation |
| `nexora-max` | Max | Reserved; disabled pending its native model and evaluation |

These are NEXORA product identities. The names do not claim parity with other AI products. The actual NEXORA model weights, tokenizer, inference engine, training pipeline, evaluation suite, and serving capacity are separate engineering deliverables; this API patch does not pretend those assets already exist.

## Runtime boundary

The API requires a private Cloudflare Worker Service Binding named `NEXORA_MODEL_RUNTIME`. The binding must target the NEXORA-owned inference service and implement:

- `POST /v1/infer`
- Request JSON: `{ "model": "nexora-free", "messages": [...], "max_tokens": 1024, "temperature": 0.4, "request_id": "..." }`
- Success JSON: `{ "model": "nexora-free", "output": { "text": "..." } }`

The service must load and run the corresponding NEXORA-owned checkpoint. It must reject unknown model IDs and must not proxy prompts to external model APIs. The API gateway fails closed with `503 native_runtime_unavailable` when the service binding is missing; there is no external fallback.

## Endpoints

- `GET /v1/models` — authenticated NEXORA model catalogue.
- `POST /v1/chat/completions` — OpenAI-compatible, non-streaming chat completion.

Example:

```http
POST /v1/chat/completions
Authorization: Bearer nx_free_<your-secret>
Content-Type: application/json
```

```json
{
  "model": "nexora-free",
  "messages": [{ "role": "user", "content": "Explain what an API is." }],
  "max_tokens": 800
}
```

The API key's database tier determines the allowed model. Raw API keys are never stored; only SHA-256 hashes are stored. Daily request limits are enforced in D1.

## Current implementation status

Implemented in this API slice:
- NEXORA-branded model catalogue and OpenAI-compatible endpoint.
- NEXORA API-key authentication and tier enforcement.
- Daily usage accounting.
- Private service-binding contract to the NEXORA-owned inference runtime.
- Fail-closed behavior: no third-party model fallback.

Still required before real answers can be generated:
1. Build/train or otherwise produce NEXORA-owned model checkpoints and tokenizer assets.
2. Implement the native inference engine that loads those checkpoints; do not wrap another provider's hosted model and call it NEXORA.
3. Deploy the inference service and bind it as `NEXORA_MODEL_RUNTIME`.
4. Benchmark quality, latency, safety, and capacity for each tier.
5. Implement developer registration, email verification, secure key creation/revocation dashboard, and tier entitlements.
6. Apply D1 migrations in order and deploy the Worker and Pages Function.

Until the native model weights and inference service exist, the API can authenticate keys and list model identities, but chat requests intentionally return HTTP 503. The Free tier is not yet a functioning generative model.
