# Contributing to Footprint

Thank you for contributing to **footprint**!

Footprint is an open-source intelligence (OSINT) and social intelligence platform built to discover, examine, and organize publicly accessible digital interactions.

---

## 1. Development Principles

1. **Modularity**: New discovery providers, extractors, and matchers should be independent, reusable components.
2. **Honesty and Verification**: Never claim exhaustive search when the underlying data source is heuristic. Always distinguish between candidates, inspected posts, and verified matches.
3. **Privacy & Ethical Scope**: Only interact with publicly accessible information. Do not build features that bypass private account restrictions, authentication controls, or platform safeguards.
4. **Lightweight & Resource-Conscious**: Keep footprint efficient and capable of running smoothly on modest hardware (e.g., Linux Mint with 4 GB RAM).
5. **Session Safety**: Never commit credentials, active session JSONs, cookies, or personal investigation data.

---

## 2. Setting Up for Development

See [docs/setup/INSTALLATION.md](docs/setup/INSTALLATION.md) for full instructions on setting up a virtual environment and installing dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install -r requirements-dev.txt
```

---

## 3. Running Tests

Before submitting changes, ensure the entire test suite passes:

```bash
pytest
```

Add unit tests for any new functionality in `tests/unit/` or integration tests in `tests/integration/`.

---

## 4. Documentation

- Document new technical decisions in `docs/decisions/` using the Architecture Decision Record (ADR) format.
- Update `docs/roadmap/ROADMAP.md` and `docs/development/DEVELOPMENT_LOG.md` when completing milestones.
- Keep `README.md` as the high-level project entry point.

---

## 5. Licensing

Footprint is licensed under the **GNU General Public License v3.0 (GPL-3.0)**. All contributions are subject to this license. Please maintain existing copyright notices and add appropriate attribution for new code.
