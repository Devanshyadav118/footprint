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
  - Authored foundational documentation:
    - [docs/architecture/ARCHITECTURE.md](docs/architecture/ARCHITECTURE.md)
    - [docs/roadmap/ROADMAP.md](docs/roadmap/ROADMAP.md)
    - [docs/setup/INSTALLATION.md](docs/setup/INSTALLATION.md)
    - [docs/development/DEVELOPMENT_LOG.md](docs/development/DEVELOPMENT_LOG.md)
    - [docs/security/SECURITY.md](docs/security/SECURITY.md)
    - ADR 01–04 in [docs/decisions/](docs/decisions/)
  - Configured git remotes (`upstream` -> `Datalux/Osintgram`, `origin` -> `Devanshyadav118/footprint`).
  - Published initial clean foundation to GitHub repository.

- [x] **Phase 2: Discovery Engine**
  - Implemented modular discovery provider architecture (`src/discovery/base.py`, `src/discovery/models.py`).
  - Implemented input normalization and validation (`src/discovery/normalizer.py`):
    - Username normalizer: accepts `@user`, `user`, or profile URLs; validates length, characters, and period rules.
    - URL normalizer: canonicalizes `/p/`, `/reel/`, `/tv/`; extracts shortcodes; rejects unrelated domains.
  - Implemented working discovery providers (`src/discovery/providers/`):
    - `DirectInputProvider`: manual post/reel URL submissions; zero API keys required.
    - `SearchEngineDiscoveryProvider`: Google Programmable Search & Bing Web Search integrations with graceful fallback when unconfigured.
    - `MockDiscoveryProvider`: deterministic mock provider for testing.
  - Implemented multi-provider `DiscoveryManager` (`src/discovery/manager.py`) with shortcode deduplication, provenance tracking, and error isolation.
  - Implemented thread-safe SQLite persistence (`src/discovery/storage.py`) in `data/discovery.sqlite3`.
  - Integrated REST API endpoints (`src/api/discovery.py`) into FastAPI app (`/api/discovery/*`).
  - Added 37 automated unit and integration tests (192 total tests passing).
  - Authored ADR 05 ([docs/decisions/2026-11-03_05_discovery-engine-provider-architecture.md](docs/decisions/2026-11-03_05_discovery-engine-provider-architecture.md)).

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
- **Test Status:** 192 passed, 0 failed
- **Active Backend:** Instagrapi (`config/instagrapi_session.json` present locally) & HikerAPI (optional)
- **Active Discovery Providers:** `direct_input` (operational), `search_engine` (credential-based)
- **Local Host:** Linux Mint (~4 GB RAM)
