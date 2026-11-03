# ADR 05: Discovery Engine Provider Architecture & Candidate Provenance

**Date:** 2026-11-03  
**Status:** Accepted  

---

## Context
Instagram does not expose an inverted index query to search for all posts commented on by an account. Therefore, discovering candidate posts where a target username may have interacted requires aggregating potential post URLs from disparate sources (manual investigator input, search engine indexers, community hashtags, and user mentions).

These sources vary in availability, reliability, and credential requirements:
- Direct user input requires no external network or API credentials and operates 100% locally.
- Search engine APIs (Google Programmable Search, Bing Web Search) require API keys and search engine IDs.
- Future scrapers or community providers may require proxy routing or rate limit handling.

We need a flexible, modular architecture that executes available discovery providers, gracefully isolates provider failures, normalizes candidate URLs to canonical forms, eliminates duplicate posts within an investigation, and preserves full discovery provenance.

## Decision
1. **Provider-Based Architecture**:
   - Define `BaseDiscoveryProvider` with standardized lifecycle: `name`, `description`, `is_available() -> (bool, str)`, and `search(target_username, limit, **kwargs) -> List[CandidatePost]`.
   - The `DiscoveryManager` coordinates providers without knowing their underlying protocol or API.
   - Provider failures are isolated: if an external search provider fails or hits a rate limit, other registered providers continue uninterrupted.
2. **Canonical Shortcode Deduplication**:
   - Candidate posts are uniquely identified by their base64 Instagram shortcode (`shortcode`).
   - If multiple providers identify the same post, the candidate record is deduplicated, and discovery provenance from all providers is merged into `candidate.provenance`.
3. **Strict Candidate Distinction**:
   - A discovered post is explicitly classified as a **candidate lead** (`DiscoveryStatus.DISCOVERED`, `InspectionStatus.PENDING`).
   - Search engine mentions are never conflated with verified comments.
4. **Lightweight SQLite Persistence**:
   - Investigations and candidate posts are persisted in a thread-safe SQLite store (`data/discovery.sqlite3`).
   - SQLite tables use WAL mode, foreign keys, and indexes on `investigation_id`, `shortcode`, and `target_username`.

## Consequences
- High extensibility: new discovery providers (e.g. DuckDuckGo, hashtag harvesters) can be added simply by implementing `BaseDiscoveryProvider`.
- Footprint remains functional out-of-the-box using the `DirectInputProvider` even when no search engine API keys are configured.
- Zero credential leakage: search engine keys are loaded from environment variables or `config/credentials.ini` (which is strictly git-ignored).
