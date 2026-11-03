# Footprint — Development Log

## 2026-11-03 — Phase 2: Discovery Engine Implementation

### Activities Executed:
1. **Designed & Built Provider-Based Discovery Architecture**:
   - `src/discovery/base.py`: Created `BaseDiscoveryProvider` abstract interface exposing `name`, `description`, `is_available() -> (bool, str)`, and `search(target_username, limit, **kwargs) -> List[CandidatePost]`.
   - `src/discovery/models.py`: Built Pydantic models for `CandidatePost`, `Investigation`, `DiscoveryResult`, `DiscoveryProvenance`, with enums `ContentType`, `DiscoveryStatus`, and `InspectionStatus`.
   - `src/discovery/normalizer.py`:
     - Username Normalizer & Validator: Accepts clean handles, `@handles`, or profile URLs. Enforces Instagram rules (1-30 chars, alphanumeric + dots/underscores, no consecutive dots, no leading/trailing dots).
     - URL Normalizer & Shortcode Extractor: Normalizes `/p/`, `/reel/`, and `/tv/` URLs to canonical form (`https://www.instagram.com/{tag}/{shortcode}/`), extracts shortcodes, and rejects unrelated domains.
2. **Implemented Discovery Providers**:
   - `DirectInputProvider` ([`src/discovery/providers/direct_input.py`](file:///home/devansh/Downloads/Devansh%20projects/footprint/src/discovery/providers/direct_input.py)):
     - Operates 100% locally with zero external API credentials.
     - Accepts lists of candidate URLs or shortcodes, validates them, and preserves original input strings in provenance.
   - `SearchEngineDiscoveryProvider` ([`src/discovery/providers/search_engine.py`](file:///home/devansh/Downloads/Devansh%20projects/footprint/src/discovery/providers/search_engine.py)):
     - Extensible provider with adapters for `GoogleProgrammableSearchBackend` and `BingWebSearchBackend`.
     - Executes dork queries targeting publicly indexed Instagram posts: `site:instagram.com/p/ "<username>"`.
     - Graceful fallback: If unconfigured, marks provider as unavailable without crashing or blocking the application.
     - Credentials read securely from environment variables (`GOOGLE_SEARCH_API_KEY`, `GOOGLE_SEARCH_CX`, `BING_SEARCH_API_KEY`) or `config/credentials.ini`.
   - `MockDiscoveryProvider` ([`src/discovery/providers/mock_provider.py`](file:///home/devansh/Downloads/Devansh%20projects/footprint/src/discovery/providers/mock_provider.py)):
     - Provides deterministic mock candidate posts for testing and offline development.
3. **Multi-Provider Discovery Manager & Deduplication**:
   - `DiscoveryManager` ([`src/discovery/manager.py`](file:///home/devansh/Downloads/Devansh%20projects/footprint/src/discovery/manager.py)):
     - Coordinates provider execution with failure isolation (one provider's error does not abort remaining providers).
     - Deduplicates candidates across providers using the Instagram shortcode as the canonical key.
     - Merges discovery provenance so investigators see every source that identified the candidate post.
4. **SQLite Persistence**:
   - `DiscoveryStorage` ([`src/discovery/storage.py`](file:///home/devansh/Downloads/Devansh%20projects/footprint/src/discovery/storage.py)):
     - Thread-safe SQLite store located at `data/discovery.sqlite3` (git-ignored).
     - Tracks investigations, candidate status, discovery timestamps, and merged provenance.
5. **FastAPI Endpoints**:
   - `src/api/discovery.py` integrated into `src/web/app.py`:
     - `GET /api/discovery/providers`: List registered providers and readiness status.
     - `POST /api/discovery/search`: Run discovery for target username.
     - `GET /api/discovery/investigations`: List recent investigations.
     - `GET /api/discovery/{investigation_id}`: Get investigation details.
     - `GET /api/discovery/{investigation_id}/candidates`: Get candidates with optional status filter.
     - `POST /api/discovery/{investigation_id}/candidates`: Add manual URLs to an investigation.
     - `PATCH /api/discovery/candidates/{candidate_id}`: Update candidate inspection status.
6. **Documentation & ADRs**:
   - Authored ADR 05 ([`docs/decisions/2026-11-03_05_discovery-engine-provider-architecture.md`](file:///home/devansh/Downloads/Devansh%20projects/footprint/docs/decisions/2026-11-03_05_discovery-engine-provider-architecture.md)).
   - Updated `config/credentials.ini.example` with search provider templates.
   - Updated `docs/architecture/ARCHITECTURE.md`, `docs/roadmap/ROADMAP.md`, `STATE.md`, and `INDEX.md`.
7. **Automated Testing**:
   - Added 37 new unit and integration tests across 5 test modules.
   - Total test suite: **192 passed, 0 failed**.

---

## 2026-11-03 — Project Initialization & Foundation (Phase 0 & Phase 1)

### Activities Executed:
1. **Full Repository & Architecture Audit (Phase 0)**:
   - Inspected inherited `Datalux/Osintgram` codebase (FastAPI web server, `OsintgramService`, `InstagrapiClient` adapter, SQLite cache, dossier diffing).
   - Audited existing comment extraction capabilities (`get_post_comments`, `_get_comments`, `get_comment_data`). Identified that existing capabilities only extract comments on specific supplied posts or target user feeds, lacking reverse comment discovery.
   - Audited authentication and session persistence mechanisms (`config/instagrapi_session.json`, `scripts/instagrapi_login.py`).
   - Audited licence compliance under GNU General Public License v3.0 (GPL-3.0).
   - Executed complete test suite (155 tests passing).

2. **Project Structure Alignment (Phase 1)**:
   - Adapted organizational philosophy from Devansh's `psti8-sex-bias-review` research project to a structured software engineering hierarchy.
   - Created modular directory structure:
     - `src/core/`, `src/discovery/`, `src/platforms/instagram/`, `src/comment_engine/`, `src/matching/`, `src/storage/`, `src/api/`
     - `frontend/`
     - `tests/unit/`, `tests/integration/`, `tests/fixtures/`
     - `research/sources/`, `research/notes/`, `research/topics/`
     - `docs/architecture/`, `docs/decisions/`, `docs/roadmap/`, `docs/setup/`, `docs/security/`, `docs/development/`
     - `data/staging/`, `data/processed/`, `data/exports/`
   - Added `.gitkeep` files to preserve data directories in version control without committing investigator data.

3. **Security & Repository Hygiene Hardening**:
   - Fortified `.gitignore` with comprehensive exclusions for active session JSONs, cookies, `.env`, credentials INI files, SQLite caches, log files, and raw data files.
   - Verified that existing working configuration (`config/instagrapi_session.json`, `config/credentials.ini`, `cache/requests.sqlite3`) remains fully functional locally while strictly excluded from git.

4. **Documentation Baseline Authored**:
   - `docs/architecture/ARCHITECTURE.md`: High-level system design, Reverse Comment Search 4-stage pipeline, and verification status taxonomy.
   - `docs/roadmap/ROADMAP.md`: Detailed 9-phase roadmap from baseline audit through multi-platform expansion.
   - `docs/decisions/`: ADR 01 (Lineage & Licence), ADR 02 (Reverse Comment Search), ADR 03 (Credentials & Sessions), ADR 04 (Low-Resource Environment).
   - `docs/setup/INSTALLATION.md`: Step-by-step installation, virtual environment setup, session authentication, and test runner instructions.
   - `README.md` & `CONTRIBUTING.md`: Modern entry points with clear attribution and project vision.
   - `INDEX.md` & `STATE.md`: Root indices tracking active status and directory navigation.

5. **Git & Remote Setup**:
   - Configured `upstream` remote to `https://github.com/Datalux/Osintgram.git` to preserve original history and attribution.
   - Configured `origin` remote to `git@github.com:Devanshyadav118/footprint.git`.
