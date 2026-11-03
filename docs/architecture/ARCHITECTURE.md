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
3. **Respect for Platform Boundaries**:
   - Only operates on publicly accessible data.
   - Does not bypass private account restrictions, 2FA, or platform safeguards.
   - Employs polite request pacing, jitter, and caching to avoid account blocks.
4. **Resource-Conscious Design**:
   - Optimized for resource-constrained environments (e.g., Linux Mint on 4 GB RAM).
   - Avoids monolithic local AI models or heavyweight background workers when lightweight deterministic heuristics suffice.
5. **Session & Credential Safety**:
   - Credentials and session dumps are never committed to version control.
   - Session reuse avoids repeated interactive logins.

---

## 3. High-Level Modular Structure

```
footprint/
├── src/
│   ├── core/               # Shared models, exceptions, configuration, and logging
│   ├── discovery/          # Candidate post discovery providers & deduplication manager
│   │   ├── base.py         # BaseDiscoveryProvider interface
│   │   ├── models.py       # CandidatePost, Investigation, ContentType, Status Enums
│   │   ├── normalizer.py   # Username & URL normalizers, shortcode extractors
│   │   ├── manager.py      # DiscoveryManager multi-provider orchestrator
│   │   ├── storage.py      # SQLite persistence (data/discovery.sqlite3)
│   │   └── providers/      # DirectInputProvider, SearchEngineDiscoveryProvider, MockProvider
│   ├── platforms/          # Platform adapters
│   │   └── instagram/      # Instagram-specific implementations (Instagrapi, HikerAPI)
│   ├── comment_engine/     # Resilient comment extraction and pagination
│   ├── matching/           # Exact username matching, normalization, and confidence scoring
│   ├── storage/            # SQLite request cache, history, and dossier management
│   ├── api/                # FastAPI backend endpoints and schemas
│   │   └── discovery.py    # Discovery REST endpoints (/api/discovery/*)
│   └── web/                # Web application serving and legacy service bridge
├── frontend/               # Investigation dashboard static assets (HTML/CSS/JS)
├── scripts/                # Standalone utilities (session login, inspection helpers)
├── tests/                  # Test suites (unit, integration, fixtures)
├── research/               # Technical notes, sources, and feasibility studies
├── docs/                   # Architecture, ADRs, roadmap, setup, security, development
└── data/                   # Staging, processed, and exports (git-ignored)
```

---

## 4. Pipeline Details: Reverse Comment Search

### 4.1 Discovery Engine (`src/discovery/`)
Finds candidate public posts and Reels where `@username` may have interacted.
- **`BaseDiscoveryProvider`**: Standardized provider contract (`name`, `description`, `is_available`, `search`).
- **`DirectInputProvider`**: Accepts manually supplied URLs or shortcodes (`/p/`, `/reel/`, `/tv/`). Works 100% locally with zero external API credentials.
- **`SearchEngineDiscoveryProvider`**: Extensible search provider querying Google Programmable Search or Bing Web Search for indexed mentions (`site:instagram.com/p/ "<user>"`).
- **`MockDiscoveryProvider`**: Deterministic mock provider for tests and offline demonstrations.
- **`DiscoveryManager`**: Executes providers, handles provider failure isolation, normalizes candidate URLs, and merges discovery provenance for duplicate findings.
- **`DiscoveryStorage`**: Thread-safe SQLite store (`data/discovery.sqlite3`) for investigations and candidates.

Candidate data structure:
```python
class CandidatePost(BaseModel):
    candidate_id: str
    investigation_id: Optional[str]
    target_username: str
    post_url: str  # Canonical: https://www.instagram.com/p/{shortcode}/
    original_url: str
    shortcode: str
    content_type: ContentType  # POST, REEL, TV, UNKNOWN
    discovery_provider: str
    discovery_query: Optional[str]
    discovery_timestamp: str
    post_owner: Optional[str]
    discovery_status: DiscoveryStatus  # DISCOVERED, DUPLICATE
    inspection_status: InspectionStatus  # PENDING, INSPECTED, VERIFIED, UNAVAILABLE, FAILED
    provenance: List[DiscoveryProvenance]
    metadata: Dict[str, Any]
```

### 4.2 Discovery REST API Endpoints (`src/api/discovery.py`)
- `GET /api/discovery/providers`: List registered providers and their availability status.
- `POST /api/discovery/search`: Start discovery for a target username with selected providers.
- `GET /api/discovery/investigations`: List recent discovery investigations.
- `GET /api/discovery/{investigation_id}`: Get metadata for an investigation.
- `GET /api/discovery/{investigation_id}/candidates`: Get candidates with optional `status` filter.
- `POST /api/discovery/{investigation_id}/candidates`: Add manual URLs to an investigation.
- `PATCH /api/discovery/candidates/{candidate_id}`: Update inspection status/metadata.

### 4.3 Comment Extraction Engine (`src/comment_engine/`) — Phase 3
Retrieves accessible comments from candidate posts using the active Instagram backend adapter (`InstagrapiClient` or API proxy).
- Decodes shortcode to numeric media ID locally (zero API cost for `/p/` and `/reel/` URLs).
- Paginates comments with rate-limit tracking.
- Distinguishes between `MediaNotFound` (deleted/private post) and transient network timeouts.
- Avoids redundant re-fetching by checking the SQLite request cache.

### 4.4 Username Matching Engine (`src/matching/`) — Phase 4
Evaluates retrieved comments against the target query.
- **Critical distinction**: Mentions inside comment text (e.g., *"Hey @target look at this"*) must **never** be conflated with the author of the comment.
- Normalizes usernames (case-folding, trimming whitespace).
- Matches on `comment.author.username == target_username`.
- Assigns match confidence: `VERIFIED` (exact author match) vs `MENTION` (target mentioned in text by another user).

### 4.5 Presentation & Investigation Dashboard — Phase 5
- Displays real-time progress of discovery, inspection, and verified matches.
- Surfaces post owner, comment text, comment timestamp, and direct link.
- Offers structured export to CSV and JSON.

---

## 5. Security & Isolation

- **Localhost Binding**: FastAPI server binds strictly to `127.0.0.1`.
- **DNS Rebinding Protection**: Host and Origin headers are verified against localhost.
- **Export Sanitization**: CSV formula injection prevention (cells beginning with `=`, `+`, `-`, or `@` are safely prefixed).
- **Zero-Secret Commits**: `.gitignore` strictly protects `.env`, `credentials.ini`, `instagrapi_session.json`, and `data/*.sqlite3`.
