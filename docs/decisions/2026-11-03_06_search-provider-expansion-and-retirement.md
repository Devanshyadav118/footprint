# ADR 06: Discovery Provider Correction, Expansion, and Lifecycle Governance

**Date:** 2026-11-03  
**Status:** Accepted  

---

## Context
During Phase 2, initial search provider adapters were drafted around Google Custom Search and Microsoft Bing Web Search API v7. However, an audit of external search API lifecycles revealed critical industry changes:
1. **Microsoft Bing Search API Retirement**: Microsoft officially and permanently retired the Bing Search APIs on August 11, 2025 (Official announcement: `https://learn.microsoft.com/en-us/lifecycle/announcements/bing-search-api-retirement`). Retaining Bing as an operational provider causes runtime errors for users and misleads investigators.
2. **Google Custom Search JSON API Sunset**: Google closed the Custom Search JSON API to new customers and announced its permanent discontinuation on January 1, 2027 (`https://developers.google.com/custom-search/v1/overview`). Relying on Google as the default discovery provider creates an unsustainable architectural dependency.
3. **No LLM in Search Principle**: Footprint's discovery engine must strictly avoid LLM dependencies or AI agents for search/retrieval. All discovery providers must operate through direct, conventional HTTP APIs returning structured JSON.

We need a resilient, future-proof search provider portfolio with clear lifecycle governance: retiring non-functional APIs, isolating deprecated services, and integrating modern, high-quality search APIs (Brave, Serper, Exa).

---

## Decision

### 1. Retirement of Microsoft Bing
- Remove `BingWebSearchBackend` from operational search workflows.
- Create `RetiredBingProvider` in `src/discovery/providers/retired_bing.py` with `is_retired=True` and `is_available() -> (False, "Retired on August 11, 2025")`.
- Remove Bing configuration from `.env.example` and `config/credentials.ini.example`.
- Ensure `DiscoveryManager.discover()` explicitly rejects any request specifying `"bing"` with a descriptive `DiscoveryError`.

### 2. Isolation and Deprecation of Google Custom Search
- Isolate the Google implementation into `src/discovery/providers/google_custom_search.py`.
- Mark the provider with `is_deprecated=True`.
- It will NOT run by default in multi-provider auto-discovery unless explicitly requested or when it is the sole configured search provider.
- Keep the implementation clean and decoupled so it can be deleted on January 1, 2027 without impacting the rest of the application.

### 3. Implementation of Brave Search API (`brave`)
- Implement `BraveSearchProvider` in `src/discovery/providers/brave_search.py`.
- Connects directly to Brave's official Search API (`GET https://api.search.brave.com/res/v1/web/search`) via HTTP using `BRAVE_SEARCH_API_KEY`.
- Becomes the primary recommended modern web search provider for Footprint.

### 4. Implementation of Serper Google Search API (`serper`)
- Implement `SerperSearchProvider` in `src/discovery/providers/serper.py`.
- Connects directly to Serper's Google Search API (`POST https://google.serper.dev/search`) via HTTP using `SERPER_API_KEY`.
- Offers Google indexing coverage without relying on Google's sunsetting legacy API.

### 5. Evaluation and Integration of Exa Search API (`exa`)
- Evaluated Exa's search API: standard keyword retrieval (`type="keyword"` with `includeDomains=["instagram.com"]`) provides direct, structured Instagram post URLs.
- Implement `ExaSearchProvider` in `src/discovery/providers/exa_search.py` strictly in keyword mode—zero generative AI, zero summaries, zero LLM dependencies.

### 6. Provider Quality Metrics & Execution Strategies
- Extend `DiscoveryResult` with `ProviderMetrics`: tracking queries executed, raw results, valid Instagram URLs, duplicates, errors, rate limits, and latency per provider.
- Support Strategy A (Single provider), Strategy B (Multi-provider with shortcode deduplication and provenance merging), and Strategy C (Direct input without credentials).

---

## Consequences
- 100% operational search engine providers without deprecated or defunct defaults.
- Footprint runs completely out-of-the-box without search API keys via `direct_input`.
- No LLM dependencies or AI costs for search discovery.
- Detailed provider metrics allow tracking which search engine yields the highest-quality candidate posts.
