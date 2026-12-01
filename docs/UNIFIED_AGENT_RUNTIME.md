# NEXORA Unified Agent Runtime — Integration Foundation

## Purpose

NEXORA remains the central intelligence and user-facing application. This integration foundation records the seven requested agent platforms behind one stable registry so they can be connected incrementally without pretending that a source checkout is a running service.

## Platforms

| ID | Platform | Intended responsibility | Recommended runtime |
|---|---|---|---|
| `hermes` | Hermes Agent | Persistent assistant and delegated workflows | Termux or remote Linux service |
| `autogpt` | AutoGPT | Goal decomposition and bounded task execution | Remote Linux service |
| `openclaw` | OpenClaw | User-authorized browser and application interactions | Isolated remote service |
| `openhands` | OpenHands | Repository-aware software engineering | Remote Linux sandbox |
| `langgraph` | LangGraph | Stateful, checkpointed workflows | Termux for compatible workloads or remote Linux |
| `crewai` | CrewAI | Role-based specialist team coordination | Termux for compatible workloads or remote Linux |
| `deerflow` | DeerFlow | Research and evidence synthesis | Remote Linux service |

LangGraph and CrewAI are workflow frameworks, not standalone autonomous services by themselves. Each platform will need an adapter appropriate to its actual API and deployment mode.

## Current implementation status

The first slice adds:

- `cloudflare/agent-platform-registry.js`: the canonical list of the seven platforms and their roles.
- `functions/api/agents.js`: read-only `GET /api/agents` endpoint.
- `cloudflare/agent-platform-registry.test.js`: registry configuration and safety tests.

The endpoint reports whether a server-side HTTPS endpoint and a sufficiently long token are configured. It never returns endpoint values or credentials.

**Configured does not mean connected.** A configured endpoint is reported as `configured_not_verified`; this phase does not send network requests to the endpoint, launch a process, or execute tasks. All external platforms remain `executionEnabled: false` until a dedicated adapter, authentication contract, health verification, authorization policy, and integration tests exist.

The current NEXORA-native six-workstream workflow remains the active orchestration path.

## Configuration names

Set these as Cloudflare Pages environment variables or secrets only when the matching service has actually been deployed:

- `HERMES_AGENT_URL`, `HERMES_AGENT_TOKEN`
- `AUTOGPT_AGENT_URL`, `AUTOGPT_AGENT_TOKEN`
- `OPENCLAW_AGENT_URL`, `OPENCLAW_AGENT_TOKEN`
- `OPENHANDS_AGENT_URL`, `OPENHANDS_AGENT_TOKEN`
- `LANGGRAPH_AGENT_URL`, `LANGGRAPH_AGENT_TOKEN`
- `CREWAI_AGENT_URL`, `CREWAI_AGENT_TOKEN`
- `DEERFLOW_AGENT_URL`, `DEERFLOW_AGENT_TOKEN`

URLs must use HTTPS and public hostnames. Tokens must be at least 16 characters. Do not place secrets in source files, frontend variables, screenshots, or chat messages.

## Security and execution rules

1. Treat all agent output, retrieved pages, repository content, and tool results as untrusted data.
2. Use a separate adapter and credential for each platform; never share one platform token across agents.
3. Do not allow an agent to select arbitrary callback URLs or pass through arbitrary network destinations.
4. Validate task type, input size, timeouts, concurrency, and response schema at every adapter boundary.
5. Keep computer interaction, code execution, repository writes, deployments, account changes, and other consequential actions behind explicit user approval.
6. Run code-execution and browser-capable systems in isolated remote environments without production secrets by default.
7. Record task IDs, selected platform, approval state, timestamps, outcome, and bounded diagnostics. Never log credentials or sensitive request bodies.
8. Do not report an agent as online, connected, or successful until an authenticated health check and an end-to-end test have passed.

## Next implementation stages

1. Add a typed adapter contract and task envelope.
2. Connect one platform at a time, beginning with a low-risk read-only operation.
3. Add authenticated health checks and per-platform timeout/rate limits.
4. Add an approval queue for operations with side effects.
5. Add durable task state and audit events.
6. Add UI visibility for configured, verified, unavailable, and disabled states.
7. Run end-to-end tests in the actual hosting environment before enabling execution.

## Verification

Run:

```bash
npm test
npm run build
```

The registry unit tests are included in the test script after this foundation is merged. A passing registry test does not prove that any external agent runtime has been deployed or connected.
