# STATE.md — Project Status

**Project:** `footprint`  
**Current Phase:** Phase 3 (Comment Extraction Engine)  
**Last Updated:** 2026-11-03  

---

## 1. Execution Status by Phase

- [x] **Phase 0: Repository Audit and Baseline**
  - Audited legacy Osintgram architecture (`src/osint_service.py`, `src/instagrapi_backend.py`, `src/web/`).
  - Validated test suite: 155/155 tests passing.
  - Audited licensing (GPLv3 compliance) and copyright attribution.
  - Confirmed security posture: localhost binding, DNS rebinding guards, credential leak prevention.

- [x] **Phase 1: Product Identity and Foundation**
  - Directory skeleton created (`src/core/`, `src/discovery/`, `src/comment_engine/`, `src/matching/`, `docs/`, `research/`, `data/`).
  - Fortified `.gitignore` with strict exclusion for sessions, caches, `.env`, credentials, and data exports.
  - Authored foundational documentation and ADRs (ADR 01–04).
  - Configured git remotes (`upstream` -> `Datalux/Osintgram`, `origin` -> `Devanshyadav118/footprint`).
  - Published initial clean foundation to GitHub repository.

- [x] **Phase 2: Discovery Engine Foundation**
  - Implemented modular discovery provider architecture (`src/discovery/base.py`, `src/discovery/models.py`).
  - Input normalizer and URL shortcode extractor (`src/discovery/normalizer.py`).
  - Direct input provider and deterministic mock provider.
  - Multi-provider `DiscoveryManager` with shortcode deduplication and provenance merging.
  - SQLite persistence (`src/discovery/storage.py`) in `data/discovery.sqlite3`.
  - Integrated REST API endpoints (`src/api/discovery.py`).

- [x] **Phase 2.1: Provider Correction and Expansion**
  - Retired Microsoft Bing Search API following official retirement on August 11, 2025. Created `RetiredBingProvider` stub; prevented accidental selection.
  - Isolated and deprecated Google Custom Search JSON API (`GoogleCustomSearchProvider`, scheduled sunset Jan 1, 2027); removed as default.
  - Implemented `BraveSearchProvider` via direct HTTP calls to Brave Web Search API (`BRAVE_SEARCH_API_KEY`).
  - Implemented `SerperSearchProvider` via direct HTTP calls to Serper Google Search API (`SERPER_API_KEY`).
  - Evaluated and implemented `ExaSearchProvider` strictly in keyword retrieval mode (`type="keyword"` with `includeDomains=["instagram.com"]`), zero LLM/AI dependencies (`EXA_API_KEY`).
  - Implemented `ProviderMetrics` tracking queries, raw results, valid URLs, duplicates, invalid URLs, errors, rate limits, and latency.
  - Supported Strategy A (single provider), Strategy B (multi-provider), and Strategy C (direct input without credentials).
  - Created `.env.example` and updated `config/credentials.ini.example`.
  - Authored ADR 06 ([docs/decisions/2026-11-03_06_search-provider-expansion-and-retirement.md](docs/decisions/2026-11-03_06_search-provider-expansion-and-retirement.md)).
  - Complete automated test suite: 202 tests passing.

- [ ] **Phase 3: Comment Extraction Engine** (Next Up)
  - Connect candidate posts to resilient comment retrieval.
  - Local shortcode-to-media-pk resolution.
  - Cursor-based comment pagination with polite rate limiting.
  - Error classification for unavailable or private posts.

- [ ] **Phase 4: Username Matching Engine**
- [ ] **Phase 5: Investigation Dashboard**
- [ ] **Phase 6: Investigation Management and Export**
- [ ] **Phase 7: Reliability and Testing**
- [ ] **Phase 8: Long-term Multi-Platform Expansion**

---

## 2. Active Technical Baseline
- **Python Version:** 3.12.3
- **Test Status:** 202 passed, 0 failed
- **Active Backend:** Instagrapi (`config/instagrapi_session.json` present locally) & HikerAPI (optional)
- **Active Discovery Providers:**
  - `direct_input`: Active (zero API keys needed)
  - `brave`: Active when configured (`BRAVE_SEARCH_API_KEY`)
  - `serper`: Active when configured (`SERPER_API_KEY`)
  - `exa`: Active when configured (`EXA_API_KEY`, keyword retrieval mode)
  - `google_custom_search`: Deprecated (sunsets Jan 1, 2027)
  - `bing`: Retired permanently (Aug 11, 2025)
  - `mock`: Active for offline tests
- **Local Host:** Linux Mint (~4 GB RAM)
