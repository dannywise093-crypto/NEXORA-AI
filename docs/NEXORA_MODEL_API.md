# NEXORA Model API

The NEXORA developer API exposes NEXORA-owned model IDs and routes inference only to the private NEXORA native runtime. It does not fall back to NVIDIA, OpenRouter, Workers AI, or another hosted model provider.

## Model catalogue

| Public model ID | Tier | Native artifact status | Availability |
|---|---|---|---|
| `nexora-free` | Free | Small from-scratch prototype architecture defined; trained checkpoint not yet supplied | API route is wired, but returns 503 until the private runtime and checkpoint are deployed |
| `nexora-medium` | Medium | Planned larger native architecture | Disabled |
| `nexora-high` | High | Planned larger native architecture | Disabled |
| `nexora-max` | Max | Planned largest native architecture | Disabled |

The native model implementation and training pipeline are in [native/README.md](../native/README.md). Architecture sizes are research targets, not performance or capability guarantees. NEXORA does not yet have trained model weights.

## Endpoints

- `GET /v1/models` — authenticated model catalogue.
- `POST /v1/chat/completions` — OpenAI-compatible non-streaming chat completion.

Example request:

~~~http
POST /v1/chat/completions
Authorization: Bearer nx_free_<your-secret>
Content-Type: application/json
~~~

~~~json
{
  "model": "nexora-free",
  "messages": [
    { "role": "user", "content": "Explain what an API is." }
  ],
  "max_tokens": 64
}
~~~

The API key's database tier determines the allowed model. A caller cannot upgrade a tier by changing the request's model field. API keys are looked up by SHA-256 digest; raw keys are never stored.

## Private runtime configuration

The Cloudflare Worker requires two server-side values:

- `NEXORA_MODEL_RUNTIME_URL` — HTTPS base URL of the private NEXORA-native runtime.
- `NEXORA_MODEL_RUNTIME_TOKEN` — bearer token shared with that runtime.

The Worker sends only the assigned NEXORA model ID, validated messages, output limit, and temperature to the private runtime. The runtime must load a NEXORA-produced checkpoint. The Worker deliberately makes no external-provider fallback if the runtime is absent or fails.

Until a trained checkpoint is available and the private runtime is deployed, chat-completion requests return a clear 503 response. This is intentional; the API must not disguise a third-party model as NEXORA.

## Deployment prerequisites

1. Apply D1 migrations in order to the database bound as `KNOWLEDGE_DB`, including the developer identity and daily usage migrations.
2. Train and evaluate a NEXORA-native checkpoint using the pipeline in `native/`.
3. Deploy the private runtime with the checkpoint and a strong runtime bearer token.
4. Set `NEXORA_MODEL_RUNTIME_URL` and `NEXORA_MODEL_RUNTIME_TOKEN` as private Worker configuration/secrets.
5. Verify the runtime health endpoint and test the developer API with a valid Free key.
6. Keep Medium, High, and Max disabled until each has its own trained artifact, evaluation report, and compute budget.

## Not implemented yet

- A production-grade subword tokenizer.
- A sufficiently large, curated, licensed training corpus.
- Instruction tuning and preference optimization.
- Comprehensive factuality, coding, reasoning, safety, and memorization evaluations.
- Production GPU serving, autoscaling, observability, and model artifact release management.
- Developer registration, email verification, OAuth callback, sessions, account recovery, and a secure API-key dashboard.
- Streaming responses, embeddings, tool calling, billing, and higher-tier entitlements.

The native prototype is an initial research and engineering foundation, not a production-quality assistant model.
