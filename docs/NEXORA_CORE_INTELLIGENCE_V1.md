# NEXORA Core Intelligence v1

## What is implemented

The Cloudflare Worker exposes the Core workflow through the existing authenticated `POST /api/chat` endpoint when the request body includes `coreMode: true`.

The router recognizes eight NEXORA TECHNOLOGIES divisions:

1. AI & Machine Intelligence
2. Advanced Computing & Digital Infrastructure
3. Robotics & Intelligent Automation
4. Software & Application Engineering
5. Engineering Design & Simulation
6. Scientific Research & Development
7. Emerging & Next-Generation Technologies
8. Enterprise Technology Solutions

For each request, the router selects up to three relevant division brains. Each selected brain receives its own domain-specific system instructions and runs as a separate model inference call. NEXORA CORE then performs a separate synthesis call over the recorded specialist results.

## Request example

```json
{
  "messages": [
    { "role": "user", "content": "Design a robotics simulation platform using machine learning and GPU computing." }
  ],
  "coreMode": true
}
```

The endpoint uses the existing Worker authentication and configured inference providers. The browser must call the same-origin authenticated API proxy; provider credentials and gateway secrets remain server-side.

## Honest capability boundaries

- These are separately prompted and separately executed specialist inference calls, coordinated by a central synthesis call.
- They are not eight separately trained foundation models.
- Model provider and model identifiers are reported from inference results.
- A specialist is marked completed only after a substantive response passes the minimum output check.
- Failed or weak specialist responses remain visible as unavailable or invalid; they are not silently represented as successful.
- Fan-out is capped at three specialist calls per request to control latency and provider usage.
- Persistent cross-session brain memory, proprietary model training, and independently hosted models are not part of v1.
