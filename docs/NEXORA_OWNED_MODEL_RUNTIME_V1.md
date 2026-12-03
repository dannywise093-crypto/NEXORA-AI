# NEXORA Owned Model Runtime v1

## Purpose

This adds a NEXORA-controlled inference endpoint adapter so NEXORA can move away from third-party inference API keys. It is a runtime foundation, not yet a trained proprietary foundation model.

## Official model identities

| Tier | NEXORA model | Default runtime model ID |
|---|---|---|
| Free | NEXORA SPARK | `nexora-spark` |
| Medium | NEXORA PULSE | `nexora-pulse` |
| High | NEXORA APEX | `nexora-apex` |
| Max | NEXORA OMEGA MAX | `nexora-omega-max` |

These IDs are routing labels until NEXORA has trained and deployed its own checkpoints. Initially, a NEXORA-controlled server can host suitable open-weight models. Check each model's license before use or fine-tuning.

## Worker configuration

Set these as Cloudflare Worker variables/secrets:

- `NEXORA_MODEL_BASE_URL`: HTTPS base URL of the NEXORA-controlled OpenAI-compatible inference server, without `/v1/chat/completions`.
- `NEXORA_MODEL_RUNTIME_TOKEN`: optional private bearer token for the NEXORA server. This is an internal NEXORA credential, not a third-party API key.
- `NEXORA_SPARK_MODEL`, `NEXORA_PULSE_MODEL`, `NEXORA_APEX_MODEL`, `NEXORA_OMEGA_MAX_MODEL`: optional server-side model IDs.
- `NEXORA_SELF_HOSTED_ONLY=true`: fail closed when the owned endpoint is missing or unavailable. This disables NVIDIA, OpenRouter, and Cloudflare Workers AI fallback.

Do not enable self-hosted-only mode until the NEXORA endpoint is deployed and tested. Until verified account entitlements are connected server-side, the router defaults to SPARK; do not trust a client-supplied tier as proof of payment.

## Endpoint contract

The server must accept POST `{NEXORA_MODEL_BASE_URL}/v1/chat/completions` with standard chat-completions JSON and return `choices[0].message.content`. The Worker reports the provider as `NEXORA Self-Hosted Runtime` only when that endpoint actually answered.

## What is still needed

- A running inference host with suitable CPU/GPU, RAM and storage.
- Model weights and a compatible serving runtime (for example, an OpenAI-compatible llama.cpp or vLLM server).
- A secure HTTPS endpoint, health checks, request limits and monitoring.
- NEXORA-owned training data, evaluation sets, fine-tuning and eventually proprietary checkpoints.

Cloudflare Workers are the gateway; they do not host large model weights. The user's Android phone is useful for development and management but is not a realistic host for the flagship model family. A capable GPU host generally has a cost; no paid host or third-party API is activated by this change.
