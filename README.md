# footprint 👣

[![GPLv3](https://img.shields.io/badge/license-GPLv3-blue)](LICENSE)
[![Python3](https://img.shields.io/badge/python-3.10%2B-red)](https://www.python.org/)
[![Platform](https://img.shields.io/badge/initial_platform-Instagram-E4405F)](https://instagram.com)
[![Status](https://img.shields.io/badge/status-Phase%202.1%20Complete-success)](docs/roadmap/ROADMAP.md)

**footprint** is a modular open-source intelligence (OSINT) and social intelligence platform designed to discover, examine, and organize publicly accessible digital interactions.

While beginning with Instagram, the long-term vision is a platform-agnostic framework that helps investigators uncover interaction traces using identifiable search inputs rather than manually sifting through feeds.

---

## The Core Feature: Reverse Comment Search

Instagram does not offer a public API to query all posts commented on by a specific username. **footprint** addresses this with a modular, 4-stage pipeline:

```mermaid
flowchart LR
    A["Target Username<br/>(@handle)"] --> B["Discovery Engine<br/>(Candidate Posts)"]
    B --> C["Comment Extraction<br/>(Instagrapi / API)"]
    C --> D["Username Matching<br/>(Exact Author Match)"]
    D --> E["Investigation Dashboard<br/>(Verified Matches & Stats)"]
    E --> F["Structured Exports<br/>(JSON / CSV / Diff)"]
```

1. **Candidate Discovery**: Harvests candidate public posts and Reels where the target account may have commented (via search-engine indexing dorks, community hashtags, location tags, user mentions, or investigator-supplied post lists).
2. **Comment Extraction**: Retrieves accessible comments from candidate posts, resolving shortcodes to media IDs locally without spending API requests where possible.
3. **Exact Username Matching**: Evaluates retrieved comments against the target handle—strictly distinguishing between comment *authors* and mere text mentions.
4. **Verified Match Presentation**: Organizes verified findings with direct links, post owner, comment text, timestamp, and discovery source provenance.

---

## Discovery Providers & Zero-LLM Architecture

Footprint's discovery engine is **100% direct-HTTP API driven and requires NO LLM for search operations**. All discovery providers query standard web/search APIs and produce validated candidate URLs:

* **Direct Input (`direct_input`)**: Accepts manually supplied Instagram URLs and shortcodes. Always available locally with zero external API credentials.
* **Brave Search (`brave`)**: Queries Brave's official Web Search API via direct HTTP (`BRAVE_SEARCH_API_KEY`).
* **Serper (`serper`)**: Queries Serper Google Search API via direct HTTP (`SERPER_API_KEY`).
* **Exa (`exa`)**: Queries Exa search API in strict keyword retrieval mode (`type="keyword"`, `EXA_API_KEY`), with zero generative AI.
* **Google Custom Search (`google_custom_search`)**: Isolated legacy provider (**deprecated**; closed to new customers and scheduled for sunset January 1, 2027).
* **Microsoft Bing (`bing`)**: **Permanently retired** following Microsoft's API sunset on August 11, 2025.

---

## Verification Integrity & Ethical Scope

- **Public Data Only**: Operates strictly on publicly accessible interactions. Does not bypass private accounts, authentication barriers, or platform safeguards.
- **Truthful Provenance**: Clearly categorizes every record:
  - `Discovered Candidate`: Identified as a potential post.
  - `Inspected Post`: Comments successfully fetched and analyzed.
  - `Verified Match`: Exact author match confirmed against target handle.
  - `Unavailable / Failed`: Post private, deleted, rate-limited, or blocked.
- **No False Claims of Exhaustiveness**: Discovery relies on public heuristics and cannot guarantee 100% platform-wide comment enumeration.

---

## Project Structure & Documentation

Footprint follows a modular, structured engineering architecture inspired by rigorous research vault methodologies:

- **[INDEX.md](INDEX.md)**: Full repository directory index.
- **[STATE.md](STATE.md)**: Living project status and milestone tracking.
- **[docs/architecture/ARCHITECTURE.md](docs/architecture/ARCHITECTURE.md)**: System design and component interactions.
- **[docs/roadmap/ROADMAP.md](docs/roadmap/ROADMAP.md)**: Phased development roadmap (Phase 0 through Phase 8).
- **[docs/decisions/](docs/decisions/)**: Architecture Decision Records (ADRs).
- **[docs/setup/INSTALLATION.md](docs/setup/INSTALLATION.md)**: Setup, virtual environment, and credentials guide.
- **[docs/security/SECURITY.md](docs/security/SECURITY.md)**: Security boundaries, localhost isolation, and safe handling.
- **[docs/development/DEVELOPMENT_LOG.md](docs/development/DEVELOPMENT_LOG.md)**: Chronological development log.
- **[doc/web-ui.md](doc/web-ui.md)**: Baseline Web UI and tool reference guide.
- **[research/](research/)**: Technical sources, feasibility notes, and investigation manifests.

---

## Quick Start

### 1. Prerequisites
- Linux (tested on Linux Mint / Ubuntu), macOS, or Windows WSL2
- Python 3.10+ (Python 3.12 recommended)
- 2 GB RAM minimum (tested on 4 GB RAM systems)

### 2. Installation
```bash
# Clone the repository
git clone git@github.com:Devanshyadav118/footprint.git
cd footprint

# Create virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
pip install -r requirements-dev.txt
```

### 3. Session Setup
To query Instagram data using your existing account session without recurring 2FA prompts:
```bash
python scripts/instagrapi_login.py
```
*Note: Credentials and session files are stored locally in `config/` and are strictly ignored by Git.*

### 4. Run the Web Service
```bash
uvicorn src.web.app:app --host 127.0.0.1 --port 8000 --reload
```
Navigate to `http://127.0.0.1:8000` in your web browser.

### 5. Run Tests
```bash
pytest
```

---

## Lineage and Licence Attribution

**footprint** originated as a fork of [Datalux/Osintgram](https://github.com/Datalux/Osintgram) (Copyright © 2021 Giuseppe Criscione and Osintgram contributors).

We intend to transform footprint into an independently maintained OSINT and social intelligence platform with a primary focus on interaction discovery and reverse comment search.

In full compliance with the **GNU General Public License v3.0 (GPL-3.0)**:
- Footprint is licensed under the **GNU GPLv3**.
- Complete upstream Git history and original copyright notices are preserved.
- Upstream relationship is maintained via Git remotes (`upstream`).
- Modifications and independent modules are documented under `docs/decisions/` and `docs/development/`.
- See [LICENSE](LICENSE) for the full license text.
