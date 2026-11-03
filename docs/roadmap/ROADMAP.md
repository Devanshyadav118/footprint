# Footprint — Development Roadmap

**Status:** Active  
**Current Phase:** Phase 3 (Comment Extraction Engine)  
**Last Updated:** 2026-11-03  

---

## Roadmap Overview

```mermaid
flowchart TD
    P0["Phase 0: Repository Audit & Baseline"] --> P1["Phase 1: Product Identity & Foundation"]
    P1 --> P2["Phase 2: Discovery Engine Foundation"]
    P2 --> P21["Phase 2.1: Provider Correction & Expansion"]
    P21 --> P3["Phase 3: Comment Extraction Engine"]
    P3 --> P4["Phase 4: Username Matching Engine"]
    P4 --> P5["Phase 5: Investigation Dashboard"]
    P5 --> P6["Phase 6: Investigation Management & Export"]
    P6 --> P7["Phase 7: Reliability & Testing"]
    P7 --> P8["Phase 8: Long-term Multi-Platform Expansion"]
```

---

## Phase 0 — Repository Audit and Baseline `[COMPLETE ✅]`
- [x] Complete code inventory (`src/osint_service.py`, `src/instagrapi_backend.py`, `src/web/`, `tests/`).
- [x] Identify Instagram authentication and session persistence mechanisms (`config/instagrapi_session.json`).
- [x] Verify existing test suite (155 tests passing).
- [x] Audit licence requirements (GNU GPLv3 compliance and upstream attribution).
- [x] Audit security posture: localhost binding, DNS rebinding guards, credential leak prevention.

---

## Phase 1 — Product Identity and Foundation `[COMPLETE ✅]`
- [x] Establish PSTI8-inspired directory structure (`docs/`, `research/`, `data/`, `src/core/`, etc.).
- [x] Fortify `.gitignore` against sessions, credentials, SQLite caches, and personal investigation data.
- [x] Author comprehensive project documentation and ADRs (ADR 01–04).
- [x] Establish Git upstream relationship (`upstream` -> `Datalux/Osintgram`) and new origin remote (`origin` -> `Devanshyadav118/footprint`).
- [x] Publish clean initial repository to GitHub.

---

## Phase 2 — Discovery Engine Foundation `[COMPLETE ✅]`
- [x] Define abstract discovery provider interface (`BaseDiscoveryProvider`).
- [x] Implement Username Normalizer & Validator.
- [x] Implement URL Normalizer & Shortcode Extractor.
- [x] Implement Direct Input Provider (user-supplied URLs/shortcodes).
- [x] Implement Deterministic Mock Discovery Provider.
- [x] Implement Multi-Provider Discovery Manager with deduplication and provenance merging.
- [x] Implement SQLite Storage (`data/discovery.sqlite3`).
- [x] Integrate REST API endpoints (`/api/discovery/*`).

---

## Phase 2.1 — Provider Correction & Expansion `[COMPLETE ✅]`
**Goal:** Remove retired search providers, isolate deprecated APIs, implement modern direct-HTTP search providers without LLMs, and track quality metrics.

- [x] **Remove Retired Bing Search API**: Disabled operational integration following Microsoft's August 11, 2025 retirement. Created `RetiredBingProvider` stub and ensured it cannot be selected.
- [x] **Isolate & Deprecate Google Custom Search**: Isolated into `src/discovery/providers/google_custom_search.py`, marked deprecated (sunset scheduled Jan 1, 2027), and removed as default provider.
- [x] **Implement Brave Search Provider**: Created `src/discovery/providers/brave_search.py` using official Web Search API via direct HTTP (`BRAVE_SEARCH_API_KEY`).
- [x] **Implement Serper Search Provider**: Created `src/discovery/providers/serper.py` using Serper Google Search API via direct HTTP (`SERPER_API_KEY`).
- [x] **Evaluate & Implement Exa Search Provider**: Created `src/discovery/providers/exa_search.py` strictly in keyword retrieval mode (`type="keyword"`), zero LLM summaries or answer generation (`EXA_API_KEY`).
- [x] **Provider Quality Metrics**: Built `ProviderMetrics` tracking queries, raw results, valid URLs, duplicates, invalid URLs, errors, rate limits, and latency.
- [x] **Search Strategy Support**: Implemented Strategy A (single provider), Strategy B (multi-provider), and Strategy C (direct input without credentials).
- [x] **Security Configuration**: Created `.env.example` and updated `config/credentials.ini.example`.
- [x] **Author ADR 06**: Documented provider lifecycle governance, Bing retirement, and Google sunset.
- [x] **Automated Testing**: 202 total tests passing.

---

## Phase 3 — Comment Extraction Engine `[NEXT MILESTONE 🎯]`
**Goal:** Retrieve comments from accessible candidate posts with resilience, rate-limit awareness, and local shortcode resolution.

- [ ] Connect discovery candidate posts directly to comment retrieval pipeline.
- [ ] Implement local shortcode-to-media-pk resolution for `/p/`, `/reel/`, and `/tv/` URLs without network requests.
- [ ] Support robust cursor-based comment pagination with configurable depth limits.
- [ ] Implement polite request pacing and exponential backoff for Instagram rate limits.
- [ ] Handle deleted, private, or unavailable posts gracefully with explicit error categorization (`InspectionStatus.UNAVAILABLE`, `InspectionStatus.FAILED`).
- [ ] Integrate SQLite request caching to eliminate duplicate API requests.

---

## Phase 4 — Username Matching Engine
**Goal:** Implement precise matching logic to verify comment authorship while strictly avoiding false positives from comment text mentions.

---

## Phase 5 — Investigation Dashboard
**Goal:** Modern, lightweight web interface displaying real-time discovery, inspection, and verification progress.

---

## Phase 6 — Investigation Management and Export
**Goal:** Structured investigation storage, search history, and export capabilities.

---

## Phase 7 — Reliability and Testing
**Goal:** Comprehensive test coverage, validation, and resilience checks.

---

## Phase 8 — Long-Term Multi-Platform Expansion
**Goal:** Extend footprint discovery and interaction extraction to additional public platforms.
