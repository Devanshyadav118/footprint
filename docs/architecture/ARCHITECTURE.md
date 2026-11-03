# Footprint — Technical Architecture

## 1. System Vision & Overview

**footprint** is a modular open-source intelligence (OSINT) and social intelligence platform for discovering, examining, and organising publicly accessible social media interactions.

While starting with Instagram, the long-term architecture is platform-agnostic, built around verifiable interaction traces rather than manual browsing.

The core problem in social OSINT is discovering publicly visible interactions where platform APIs do not provide inverted search indexes. Specifically, **Instagram provides no public API to search for all posts commented on by a specific account**. 

Footprint addresses this with a structured, multi-stage pipeline: **Reverse Comment Search**.

```mermaid
flowchart LR
    A["Target Username<br/>(@handle)"] --> B["Discovery Engine<br/>(Candidate Posts)"]
    B --> C["Comment Extraction<br/>(Instagrapi / API)"]
    C --> D["Username Matching<br/>(Exact Author Match)"]
    D --> E["Investigation Dashboard<br/>(Verified Matches & Stats)"]
    E --> F["Structured Exports<br/>(JSON / CSV / Diff)"]
```

---

## 2. Core Architectural Principles

1. **Separation of Concerns**: Discovery, Comment Extraction, Author Matching, Storage, and Presentation are decoupled into distinct layers.
2. **Honesty and Verification Provenance**:
   - Every piece of data tracks its discovery source and verification status.
   - The platform **never claims exhaustive coverage** when relying on heuristic discovery sources.
   - Clear classification across all stages:
     - `Discovered Candidate`: Found via search engine, hashtag, or user input.
     - `Inspected Post`: Successfully retrieved comments from post.
     - `Verified Match`: Exact author match confirmed against target username.
     - `Unavailable / Failed`: Post deleted, private, rate-limited, or blocked.
3. **No LLM in Discovery/Search Operations**:
   - Footprint does **NOT** require or use an LLM for discovery providers.
   - All search providers operate through ordinary HTTP APIs returning structured JSON.
   - No generative hallucination, no LLM cost, and no prompt dependencies.
4. **Respect for Platform Boundaries**:
   - Only operates on publicly accessible data.
   - Does not bypass private account restrictions, 2FA, or platform safeguards.
   - Employs polite request pacing, jitter, and caching to avoid account blocks.
5. **Resource-Conscious Design**:
   - Optimized for resource-constrained environments (e.g., Linux Mint on 4 GB RAM).
   - Lightweight, deterministic processing without heavy background AI containers.
6. **Session & Credential Safety**:
   - Credentials and session dumps are never committed to version control.
   - Session reuse avoids repeated interactive logins.

---

## 3. High-Level Modular Structure

```
footprint/
├── src/
│   ├── core/               # Shared models, exceptions, configuration, and logging
│   ├── discovery/          # Candidate post discovery providers & deduplication manager
│   │   ├── base.py         # BaseDiscoveryProvider interface & exceptions
│   │   ├── models.py       # CandidatePost, Investigation, ProviderMetrics, Enums
│   │   ├── normalizer.py   # Username & URL normalizers, shortcode extractors
│   │   ├── manager.py      # DiscoveryManager multi-provider orchestrator
│   │   ├── storage.py      # SQLite persistence (data/discovery.sqlite3)
│   │   └── providers/      # Modular discovery providers
│   │       ├── direct_input.py         # Direct manual URL/shortcode ingestion (No API key needed)
│   │       ├── brave_search.py         # Official Brave Search API (Recommended modern provider)
│   │       ├── serper.py               # Serper Google Search API
│   │       ├── exa_search.py           # Exa keyword retrieval API (No LLM)
│   │       ├── google_custom_search.py # Legacy Google API (Deprecated, sunsets Jan 2027)
│   │       ├── retired_bing.py         # Bing API stub (Retired Aug 11, 2025)
│   │       ├── mock_provider.py        # Deterministic offline mock provider
│   │       └── search_engine.py        # Backwards-compatible facade
│   ├── platforms/          # Platform adapters
│   │   └── instagram/      # Instagram-specific implementations (Instagrapi, HikerAPI)
│   ├── comment_engine/     # Resilient comment extraction and pagination (Phase 3)
│   ├── matching/           # Exact username matching, normalization, and confidence scoring
│   ├── storage/            # SQLite request cache, history, and dossier management
│   ├── api/                # FastAPI backend endpoints and schemas
│   │   └── discovery.py    # Discovery REST endpoints (/api/discovery/*)
│   └── web/                # Web application serving and legacy service bridge
├── frontend/               # Investigation dashboard static assets (HTML/CSS/JS)
├── scripts/                # Standalone utilities (session login, inspection helpers)
├── tests/                  # Test suites (unit, integration, fixtures — 202 tests passing)
├── research/               # Technical notes, sources, and feasibility studies
├── docs/                   # Architecture, ADRs, roadmap, setup, security, development
└── data/                   # Staging, processed, and exports (git-ignored)
```

---

## 4. Discovery Engine Architecture (`src/discovery/`)

### 4.1 Provider Portfolio & Governance

| Provider | Identifier | Backend / Protocol | Credential | Lifecycle Status | Default Execution |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Direct Input** | `direct_input` | Local regex / parser | *None* | Active | Always available |
| **Brave Search** | `brave` | `GET api.search.brave.com/res/v1/web/search` | `BRAVE_SEARCH_API_KEY` | Active (Recommended) | Runs if key is set |
| **Serper** | `serper` | `POST google.serper.dev/search` | `SERPER_API_KEY` | Active | Runs if key is set |
| **Exa** | `exa` | `POST api.exa.ai/search` (`type="keyword"`) | `EXA_API_KEY` | Active (Keyword only) | Runs if key is set |
| **Google CSE** | `google_custom_search` | `GET www.googleapis.com/customsearch/v1` | `GOOGLE_SEARCH_API_KEY` + `CX` | **Deprecated** (Sunset Jan 1, 2027) | Explicit run only |
| **Bing Search** | `bing` | *Disabled* | *None* | **Retired** (Aug 11, 2025) | Disabled permanently |
| **Mock** | `mock` | In-memory generator | *None* | Test fixture | Explicit run in tests |

### 4.2 Discovery Strategies

1. **Strategy A (Single Provider)**: The user selects a specific provider (e.g. `brave` or `serper`). Only that provider executes queries and candidate URLs are returned.
2. **Strategy B (Multi-Provider)**: All operational, configured search providers execute queries. Results are merged into a unified candidate list, deduplicated by shortcode, and all discovering providers are recorded in `provenance`.
3. **Strategy C (Direct Input)**: Candidate URLs or shortcodes are manually supplied. Operates 100% locally with zero external network or search API requirements.

### 4.3 Provider Quality Metrics (`ProviderMetrics`)
Every discovery run collects detailed quality and performance metrics per provider:
- `queries_executed`: Total search API calls made.
- `raw_results_returned`: Total items received from the API.
- `valid_instagram_urls`: Results successfully normalized to Instagram post/reel URLs.
- `unique_candidate_posts`: Distinct shortcodes identified.
- `duplicate_results`: Redundant occurrences of already-seen shortcodes.
- `invalid_urls`: Non-Instagram or malformed links returned by the search engine.
- `errors`: List of error messages captured during execution.
- `rate_limited`: Flag indicating whether HTTP 429 was encountered.
- `latency_ms`: Total provider round-trip time in milliseconds.

---

## 5. Security & Isolation

- **Localhost Binding**: FastAPI server binds strictly to `127.0.0.1`.
- **DNS Rebinding Protection**: Host and Origin headers are verified against localhost.
- **Zero API Credential Commits**: All keys loaded from environment variables or `config/credentials.ini` (strictly git-ignored).
- **Export Sanitization**: CSV formula injection prevention (cells beginning with `=`, `+`, `-`, or `@` are safely prefixed).
