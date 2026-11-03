# ADR 03: Credential and Session Hygiene

**Date:** 2026-11-03  
**Status:** Accepted  

---

## Context
Footprint interacts with Instagram either via direct session persistence (`instagrapi`) or via optional third-party proxies (`HikerAPI`). Live Instagram sessions contain sensitive cryptographic cookies (`sessionid`, `csrftoken`, device fingerprints) that grant full access to the underlying Instagram account. Accidentally committing these credentials to a public or shared Git repository is a critical security vulnerability.

Furthermore, interactive authentication challenges (2FA, SMS/email codes, checkpoint challenges) cannot be completed inside headless HTTP request loops.

## Decision
1. **Interactive Session Setup Out of Band**:
   - Interactive login is handled solely via standalone CLI scripts (`scripts/instagrapi_login.py` or `scripts/set_session.py`).
   - The web server and API layer **never prompt for 2FA or attempt interactive login**; they only load an already-validated session from `config/instagrapi_session.json`.
2. **Strict Git Exclusion**:
   - `.gitignore` explicitly blocks `config/*` (except `credentials.ini.example`), `*session*.json`, `*.session`, `.env`, and local SQLite caches.
   - Pre-commit reviews and Git hygiene audits verify that zero sensitive files are staged.
3. **Localhost and DNS Rebinding Isolation**:
   - The web interface binds solely to `127.0.0.1`.
   - Host and Origin headers are strictly checked to prevent DNS-rebinding or cross-origin attacks from external web pages.

## Consequences
- Impossible to accidentally commit live sessions or passwords during normal development.
- Server restarts do not require re-entering Instagram passwords or solving recurring 2FA challenges.
- Investigation data and target accounts remain private on the investigator's local disk.
