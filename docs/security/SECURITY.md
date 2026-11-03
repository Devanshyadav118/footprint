# Footprint — Security Policy & Guidelines

## 1. Security Architecture & Boundary Enforcement

Footprint is designed with security and privacy as core engineering priorities:

1. **Localhost-Only Execution**:
   - The web server and API layer strictly bind to `127.0.0.1`.
   - Host and Origin headers are verified to reject DNS rebinding and cross-origin attacks from external web pages.
2. **Credential Isolation**:
   - Authentication secrets (`config/credentials.ini`, `config/instagrapi_session.json`, `.env`) are never committed to version control.
   - Credentials files are set to strict file permissions (`0600` / readable only by user).
3. **No Credential Echo**:
   - API tokens and session keys are never returned in full over API endpoints. Any preview is masked (e.g., `hik_...9f2c`).
4. **Data Sanitization & Formula Injection Defense**:
   - Target names, comments, and bios are treated as untrusted user input and escaped before HTML rendering.
   - CSV exports sanitize fields starting with `=`, `+`, `-`, or `@` by prefixing them with `'` to prevent formula execution in spreadsheet applications.
5. **Polite Request Pacing**:
   - Rate limiting, jitter, and response caching are employed to avoid aggressive automated scraping and preserve Instagram platform safeguards.
6. **Public Data Scope Only**:
   - Footprint operates strictly on publicly accessible data and does not circumvent private profile restrictions, authentication boundaries, or access controls.

---

## 2. Reporting a Vulnerability

If you discover a security issue or vulnerability:
- Please report it confidentially via GitHub Security Advisories or to the repository maintainer.
- Do not open a public issue for undisclosed security vulnerabilities.
