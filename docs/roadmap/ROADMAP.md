# Footprint — Development Roadmap

**Status:** Active  
**Current Phase:** Phase 3 (Comment Extraction Engine)  
**Last Updated:** 2026-11-03  

---

## Roadmap Overview

```mermaid
flowchart TD
    P0["Phase 0: Repository Audit & Baseline"] --> P1["Phase 1: Product Identity & Foundation"]
    P1 --> P2["Phase 2: Discovery Engine"]
    P2 --> P3["Phase 3: Comment Extraction Engine"]
    P3 --> P4["Phase 4: Username Matching Engine"]
    P4 --> P5["Phase 5: Investigation Dashboard"]
    P5 --> P6["Phase 6: Investigation Management & Export"]
    P6 --> P7["Phase 7: Reliability & Testing"]
    P7 --> P8["Phase 8: Long-term Multi-Platform Expansion"]
```

---

## Phase 0 — Repository Audit and Baseline `[COMPLETE ✅]`
**Goal:** Thoroughly assess inherited Datalux/Osintgram codebase, dependencies, test coverage, and security posture without destructive rewriting.

- [x] Complete code inventory (`src/osint_service.py`, `src/instagrapi_backend.py`, `src/web/`, `tests/`).
- [x] Identify Instagram authentication and session persistence mechanisms (`scripts/instagrapi_login.py`, `config/instagrapi_session.json`).
- [x] Verify existing test suite (155 tests passing).
- [x] Audit licence requirements (GNU GPLv3 compliance and upstream attribution).
- [x] Audit security posture: localhost binding, DNS rebinding guards, credential leak prevention.
- [x] Inventory reusable components (shortcode decoder, session loader, comment pagination).
- [x] Deliver baseline architecture assessment and technical debt report.

---

## Phase 1 — Product Identity and Foundation `[COMPLETE ✅]`
**Goal:** Transition repository to **footprint** identity, establish directory structure, set up version control hygiene, and document project conventions.

- [x] Establish PSTI8-inspired directory structure (`docs/`, `research/`, `data/`, `src/core/`, etc.).
- [x] Fortify `.gitignore` against sessions, credentials, SQLite caches, and personal investigation data.
- [x] Author comprehensive project documentation (`README.md`, `ARCHITECTURE.md`, `ROADMAP.md`, `INSTALLATION.md`, `DEVELOPMENT_LOG.md`).
- [x] Create Architecture Decision Records (ADRs) in `docs/decisions/`.
- [x] Establish Git upstream relationship (`upstream` -> `Datalux/Osintgram`) and new origin remote (`origin` -> `Devanshyadav118/footprint`).
- [x] Publish clean initial repository to GitHub.

---

## Phase 2 — Discovery Engine `[COMPLETE ✅]`
**Goal:** Build a modular candidate post discovery system that finds public Instagram posts and Reels where a target account may have commented.

- [x] Define abstract discovery provider interface (`BaseDiscoveryProvider`).
- [x] Implement Username Normalizer & Validator (accepts raw username, `@handle`, or profile URL; validates Instagram rules).
- [x] Implement URL Normalizer & Shortcode Extractor (canonicalizes `/p/`, `/reel/`, `/tv/`; detects content type; rejects unrelated domains).
- [x] Implement Direct Input Provider (user-supplied post URLs, shortcodes, or lists).
- [x] Implement Extensible Search Engine Provider (supports Google Programmable Search, Bing Web Search, or graceful unconfigured fallback).
- [x] Implement Deterministic Mock Discovery Provider for offline testing.
- [x] Implement Multi-Provider Discovery Manager with deduplication and provenance merging.
- [x] Implement SQLite Storage (`data/discovery.sqlite3`) for investigation and candidate lifecycle.
- [x] Integrate clean REST API endpoints (`/api/discovery/*`) into FastAPI web application.
- [x] Comprehensive test suite for Phase 2 (37 new unit and integration tests; 192 total tests passing).

---

## Phase 3 — Comment Extraction Engine `[NEXT MILESTONE 🎯]`
**Goal:** Retrieve comments from accessible candidate posts with resilience, rate-limit awareness, and local shortcode resolution.

- [ ] Refactor comment extraction into dedicated module (`src/comment_engine/`).
- [ ] Connect discovery candidate posts directly to comment retrieval pipeline.
- [ ] Implement local shortcode-to-media-pk resolution for `/p/`, `/reel/`, and `/tv/` URLs without network requests.
- [ ] Support robust cursor-based comment pagination with configurable depth limits.
- [ ] Implement polite request pacing and exponential backoff for Instagram rate limits.
- [ ] Handle deleted, private, or unavailable posts gracefully with explicit error categorization (`InspectionStatus.UNAVAILABLE`, `InspectionStatus.FAILED`).
- [ ] Integrate SQLite request caching to eliminate duplicate API requests.

---

## Phase 4 — Username Matching Engine
**Goal:** Implement precise matching logic to verify comment authorship while strictly avoiding false positives from comment text mentions.

- [ ] Create dedicated matching module (`src/matching/`).
- [ ] Exact username matching with case-folding and Unicode normalization.
- [ ] Strict distinction between comment *author* (`comment.user.username`) and comment *mentions* (`@user` in text).
- [ ] Historical username change detection and tracking where supported by account metadata.
- [ ] Match verification scoring: `VERIFIED_AUTHOR`, `MENTION_ONLY`, `AMBIGUOUS`.

---

## Phase 5 — Investigation Dashboard
**Goal:** Modern, lightweight web interface displaying real-time discovery, inspection, and verification progress.

- [ ] Modern UI workflow: Target Input -> Candidate Discovery -> Post Inspection -> Comment Matching -> Verified Results.
- [ ] Real-time statistics: Total Candidates Discovered, Posts Inspected, Verified Comment Matches, Inaccessible Posts.
- [ ] Result card component: Post/Reel link, Post owner, Verified Comment text, Timestamp, Discovery Source badge.
- [ ] Responsive design optimized for low-memory desktop browsers.

---

## Phase 6 — Investigation Management and Export
**Goal:** Structured investigation storage, search history, and export capabilities.

- [ ] CSV Export with spreadsheet formula-injection protection (`=`, `+`, `-`, `@` escaping).
- [ ] JSON Export with full provenance and metadata.
- [ ] Investigation session history with persistent tracking.
- [ ] Duplicate management and re-inspection controls.

---

## Phase 7 — Reliability and Testing
**Goal:** Comprehensive test coverage, validation, and resilience checks.

- [ ] Unit tests for discovery providers, matching logic, and shortcode translation.
- [ ] Integration tests for comment engine and API routes.
- [ ] Mocked Instagram API fixtures for deterministic CI testing without live accounts.
- [ ] Memory footprint and performance benchmarking on 4 GB RAM host.

---

## Phase 8 — Long-Term Multi-Platform Expansion
**Goal:** Extend footprint discovery and interaction extraction to additional public platforms once Instagram support is rock-solid.

- [ ] Platform abstraction layer evaluation.
- [ ] Feasibility research for additional platforms (YouTube public comments, Reddit, Bluesky, Mastodon).
