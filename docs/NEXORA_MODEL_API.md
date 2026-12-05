# NEXORA Model API

This is the first implementation slice of NEXORA's own developer-facing, OpenAI-compatible API. It routes requests to NEXORA-branded model IDs while keeping the inference model mapping on the server.

## Model catalogue

| Public model ID | Tier | Current inference mapping | Availability |
|---|---|---|---|
| `nexora-free` | Free | `@cf/meta/llama-3.1-8b-instruct-fast` | Enabled; 50 requests per API key per UTC day |
| `nexora-medium` | Medium | `@cf/google/gemma-4-26b-a4b-it` | Reserved; disabled pending entitlement and evaluation |
| `nexora-high` | High | `@cf/zai-org/glm-4.7-flash` | Reserved; disabled pending entitlement and evaluation |
| `nexora-max` | Max | `@cf/meta/llama-3.3-70b-instruct-fp8-fast` | Reserved; disabled pending entitlement and evaluation |

These are NEXORA product tiers, not claims of parity with Gemini, Grok, Claude, or ChatGPT. The current mappings are hosted inference models; NEXORA owns the public API contract, tier policy, routing, and developer experience, but does not yet own or train the underlying model weights.

## Endpoints

- `GET /v1/models` — authenticated model catalogue.
- `POST /v1/chat/completions` — OpenAI-compatible non-streaming chat completion.

Example request:

```http
POST /v1/chat/completions
Authorization: Bearer nx_free_<your-secret>
Content-Type: application/json
```

```json
{
  "model": "nexora-free",
  "messages": [
    { "role": "user", "content": "Explain what an API is." }
  ],
  "max_tokens": 800
}
```

The API key's database tier determines the allowed model. A caller cannot upgrade their tier by changing the request's `model` field. The server caps output tokens and enforces a daily request allowance. API keys are looked up by SHA-256 digest; raw keys are never stored.

## Deployment prerequisites

1. Apply D1 migrations in order to the database bound as `KNOWLEDGE_DB`. This includes `0002_nexora_developer_identity.sql` (developer identity and API-key tables) and `0003_nexora_api_usage.sql` (daily usage ledger).
2. Confirm the deployed Worker has the `AI` binding and that the D1 binding points to the intended database.
3. Provision API keys only through the authenticated developer-account/key-creation flow. That account/key-creation flow is not part of this first API runtime slice yet.
4. Deploy the Worker and Pages Functions together, then test with a newly issued Free key.

Do not insert raw API keys into source code, commit them, or expose them in browser bundles.

## Not implemented yet

- Developer registration, email verification, Google OAuth callback, sessions, and account recovery.
- Secure one-time API key creation/revocation dashboard.
- Medium, High, and Max entitlements, billing, and quotas.
- Streaming responses, embeddings, tool calling, and model evaluation/benchmarking.
- NEXORA-owned model weights or model training/fine-tuning.

Until entitlement checks and evaluations are complete, only the Free model is enabled. Higher tiers are deliberately blocked even though their public IDs and server-side model mappings are registered.
