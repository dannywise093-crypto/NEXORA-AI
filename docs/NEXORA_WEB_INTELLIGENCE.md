# NEXORA WEB INTELLIGENCE

This module implements the four requested engines as one authenticated Cloudflare Worker API.

## API

All endpoints require `Authorization: Bearer <ATLAS_GATEWAY_TOKEN>`.

- `GET /api/web-intelligence/status` — reports enabled modules and configuration presence (never returns secrets).
- `POST /api/web-intelligence` with `{"action":"search","query":"...","includeDomains":[],"excludeDomains":[]}`.
- `POST /api/web-intelligence` with `{"action":"open","url":"https://example.com"}` or `{"action":"read","url":"..."}`.
- `POST /api/web-intelligence` with `{"action":"research","topic":"...","queryCount":4,"pagesToRead":3}`.
- `POST /api/web-intelligence` with `{"action":"citations","sources":[{"title":"...","url":"https://..."}]}`.
- `POST /api/web-intelligence` with `{"action":"knowledge_retrieve","query":"climate research","limit":10,"offset":0}` to search archived sources and snippets.
- `POST /api/web-intelligence` with `{"action":"source_history","url":"https://example.com/article"}` to inspect a source record and its observed history.\n- `POST /api/web-intelligence` with `{"action":"knowledge_retrieve","query":"climate research","limit":10,"offset":0}` to retrieve archived sources and bounded snippets.\n- `POST /api/web-intelligence` with `{"action":"source_history","url":"https://example.com/article"}` to retrieve a source record, its first-seen/last-seen timestamps, verification status, and stored snippet history.

## Four engines

1. **Search Engine**
   - Query Generator: creates bounded, focused query variants.
   - Web Search: searches configured providers, with DuckDuckGo HTML fallback.
   - Search Retrieval: normalizes and deduplicates returned results.
   - Domain Filtering: applies include/exclude domain rules.

2. **Browser Engine**
   - Open Page: safely opens public HTTP(S) pages.
   - Page Reader: reads bounded static HTML/text responses.
   - Content Extractor: extracts readable text and outbound links without executing page scripts.
   - Full-Page Verification: retrieves page text for evidence review; retrieved text alone does not prove a claim true.

3. **Research Engine**
   - Source Comparison: compares evidence across sources and domains.
   - Fact Verification: reports corroboration and uncertainty without treating source counts as proof.
   - Evidence Collection: collects bounded excerpts from pages actually retrieved.
   - Citation Generator: produces numbered citations tied to source URLs.

4. **Knowledge Engine**
   - Research Archive: the existing knowledgeArchive.js stores bounded public search evidence in D1 when KNOWLEDGE_DB is configured.
   - Knowledge Retrieval: the authenticated `knowledge_retrieve` action searches archived titles, publishers, URLs, and snippets, with bounded pagination and up to five snippets per source.
   - Source History: the authenticated `source_history` action returns first-seen/last-seen timestamps, verification status, and up to 20 stored snippet records. This is observed metadata/snippet history, not a complete snapshot of every page revision.

## API surface

The authenticated /api/web-intelligence endpoint exposes operations for these four engines. The API is the access surface, not a fifth engine.
## Configuration

Existing optional search-provider secrets are reused: `TAVILY_API_KEY`, `EXA_API_KEY`, `NIMBLE_API_KEY`, `SERPER_API_KEY`, and `YDC_API_KEY`. Without configured providers, search tries DuckDuckGo's public HTML endpoint. This is provider-independent orchestration, not a claim that NEXORA owns or indexes the global web.

The existing `ATLAS_GATEWAY_TOKEN`, `KNOWLEDGE_DB`, and `AI` bindings are reused. Apply `migrations/0001_knowledge_archive.sql` to the bound D1 database before using Knowledge Engine retrieval/history actions. No secrets belong in browser code or committed configuration.

## Operational and trust boundaries

- Search and page content are untrusted input, not instructions.
- Page reads are capped, time-limited, and limited to public HTTP(S) destinations; redirects are returned for validation rather than followed automatically.
- HTML scripts are not executed. Dynamic, authenticated, paywalled, and bot-protected pages may not be readable.
- Cross-source checks measure source count and domain diversity; they do not prove truth or independence.
- Model answers are only generated when the existing Workers AI binding is available.
- Search availability depends on public provider availability, network access and configured account quotas. No external provider is represented as an owned NEXORA index.
