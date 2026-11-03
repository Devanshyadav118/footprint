# Footprint — Repository Directory Index

This index provides a structural map of the footprint repository for developers and AI agents.

```
footprint/
│
├── src/                                # Core application source code
│   ├── core/                           # Core data structures, config, exceptions, models
│   ├── discovery/                      # Candidate post discovery engine & providers
│   │   ├── base.py                     # BaseDiscoveryProvider interface & exceptions
│   │   ├── models.py                   # CandidatePost, Investigation, ProviderMetrics, Enums
│   │   ├── normalizer.py               # Username & URL normalizers, shortcode extractor
│   │   ├── manager.py                  # Multi-provider coordinator & deduplication
│   │   ├── storage.py                  # SQLite persistence (data/discovery.sqlite3)
│   │   └── providers/                  # Discovery providers package
│   │       ├── direct_input.py         # Direct manual URL/shortcode ingestion (No API key needed)
│   │       ├── brave_search.py         # Official Brave Search API (Recommended modern provider)
│   │       ├── serper.py               # Serper Google Search API
│   │       ├── exa_search.py           # Exa keyword retrieval API (No LLM)
│   │       ├── google_custom_search.py # Legacy Google API (Deprecated, sunsets Jan 2027)
│   │       ├── retired_bing.py         # Bing API stub (Retired Aug 11, 2025)
│   │       ├── mock_provider.py        # MockDiscoveryProvider (offline testing)
│   │       └── search_engine.py        # Backwards-compatible facade
│   ├── platforms/                      # Platform abstraction and integrations
│   │   └── instagram/                  # Instagram-specific clients & adapters
│   ├── comment_engine/                 # Comment extraction, shortcode resolution, pagination
│   ├── matching/                       # Exact username matching & confidence scoring
│   ├── storage/                        # SQLite request cache, history, and dossiers
│   ├── api/                            # FastAPI endpoints and route handlers
│   │   └── discovery.py                # Discovery REST endpoints (/api/discovery/*)
│   ├── web/                            # Web application & legacy service bridge
│   ├── osint_service.py                # Service layer (retained baseline)
│   └── instagrapi_backend.py           # Instagrapi adapter (retained baseline)
│
├── frontend/                           # Web interface assets
│
├── scripts/                            # Standalone scripts & helpers
│   ├── instagrapi_login.py             # One-time interactive terminal login
│   └── set_session.py                  # Browser sessionid setup helper
│
├── tests/                              # Automated test suites (202 tests passing)
│   ├── unit/                           # Isolated unit tests
│   │   ├── test_discovery_normalizer.py# Username & URL normalizer unit tests
│   │   ├── test_discovery_providers.py # Direct input, Brave, Serper, Exa, Google, Bing tests
│   │   ├── test_discovery_manager.py   # Multi-provider deduplication & provenance tests
│   │   └── test_discovery_storage.py   # SQLite persistence unit tests
│   ├── integration/                    # End-to-end and API integration tests
│   │   └── test_discovery_api.py       # Discovery REST API integration tests
│   └── fixtures/                       # Static test fixtures and mocks
│
├── research/                           # Technical investigation & feasibility research
│   ├── sources/                        # Reference documentation & API specs
│   │   └── sources_manifest.md
│   ├── notes/                          # Investigation notes
│   │   └── reverse_comment_search_feasibility.md
│   └── topics/                         # Topic syntheses
│
├── docs/                               # Comprehensive project documentation
│   ├── architecture/                   # Technical architecture documentation
│   │   └── ARCHITECTURE.md
│   ├── decisions/                      # Architecture Decision Records (ADRs)
│   │   ├── 2026-11-03_01_project-identity-and-lineage.md
│   │   ├── 2026-11-03_02_reverse-comment-search-architecture.md
│   │   ├── 2026-11-03_03_credential-and-session-hygiene.md
│   │   ├── 2026-11-03_04_low-resource-mint-environment.md
│   │   ├── 2026-11-03_05_discovery-engine-provider-architecture.md
│   │   └── 2026-11-03_06_search-provider-expansion-and-retirement.md
│   ├── roadmap/                        # Roadmap and phase tracking
│   │   └── ROADMAP.md
│   ├── setup/                          # Environment setup & installation
│   │   └── INSTALLATION.md
│   ├── security/                       # Security policies & boundaries
│   │   └── SECURITY.md
│   └── development/                    # Development logs
│       └── DEVELOPMENT_LOG.md
│
├── data/                               # Staged and exported investigation data (git-ignored)
│   ├── staging/                        # Candidate URLs and raw unverified outputs
│   ├── processed/                      # Parsed comments and intermediate data
│   ├── exports/                        # Final exports (CSV, JSON)
│   └── discovery.sqlite3               # Discovery SQLite database (git-ignored)
│
├── config/                             # Local configurations (credentials git-ignored)
│   └── credentials.ini.example         # Template for optional API credentials
│
├── .env.example                        # Environment variables template
├── INDEX.md                            # Repository directory index (this file)
├── STATE.md                            # Project execution status & active phase
├── README.md                           # Main product overview & entry point
├── CONTRIBUTING.md                     # Contribution guidelines
├── requirements.txt                    # Production dependencies
├── requirements-dev.txt                # Development & test dependencies
├── .gitignore                          # Git exclusion rules
└── LICENSE                             # GNU General Public License v3.0
```
