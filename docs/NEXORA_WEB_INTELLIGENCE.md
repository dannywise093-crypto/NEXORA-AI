# NEXORA WEB INTELLIGENCE

This module implements the five requested layers as one authenticated Cloudflare Worker API.

## API

All endpoints require `Authorization: Bearer <ATLAS_GATEWAY_TOKEN>`.

- `GET /api/web-intelligence/status` — reports enabled modules and configuration presence (never returns secrets).
- `POST /api/web-intelligence` with `{"action":"search","query":"...","includeDomains":[],"excludeDomains":[]}`.
- `POST /api/web-intelligence` with `{"action":"open","url":"https://example.com"}` or `{"action":"read","url":"..."}`.
- `POST /api/web-intelligence` with `{"action":"research","topic":"...","queryCount":4,"pagesToRead":3}`.
- `POST /api/web-intelligence` with `{"action":"citations","sources":[{"title":"...","url":"https://..."}]}`.

## Five modules

1. Search Engine: query generation, provider-backed web search with DuckDuckGo HTML fallback, normalized retrieval and include/exclude domain filtering.
2. Browser Engine: bounded static HTML/text page opening, text extraction and outbound-link extraction. It does not execute page scripts.
3. Research Engine: multi-query research, bounded page reading, evidence extraction and transparent source/domain corroboration checks.
4. Citation Engine: source normalization, numbered URL citations and source attribution.
5. Intelligence API: bearer authentication, request validation/size limits, model integration through the existing Cloudflare Workers AI binding, and response generation.

## Configuration

Existing optional search-provider secrets are reused: `TAVILY_API_KEY`, `EXA_API_KEY`, `NIMBLE_API_KEY`, `SERPER_API_KEY`, and `YDC_API_KEY`. Without configured providers, search tries DuckDuckGo's public HTML endpoint. This is provider-independent orchestration, not a claim that NEXORA owns or indexes the global web.

The existing `ATLAS_GATEWAY_TOKEN` and `AI` bindings are reused. No secrets belong in browser code or committed configuration.

## Operational and trust boundaries

- Search and page content are untrusted input, not instructions.
- Page reads are capped, time-limited, and limited to public HTTP(S) destinations; redirects are returned for validation rather than followed automatically.
- HTML scripts are not executed. Dynamic, authenticated, paywalled, and bot-protected pages may not be readable.
- Cross-source checks measure source count and domain diversity; they do not prove truth or independence.
- Model answers are only generated when the existing Workers AI binding is available.
- Search availability depends on public provider availability, network access and configured account quotas. No external provider is represented as an owned NEXORA index.
