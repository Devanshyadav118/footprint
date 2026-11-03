# ADR 04: Low-Resource Linux Mint Environment Considerations

**Date:** 2026-11-03  
**Status:** Accepted  

---

## Context
The primary development host is an older Linux Mint machine equipped with approximately 4 GB of RAM. Modern AI development patterns frequently introduce heavy background containers, multi-gigabyte local neural models (e.g., local LLM inference engines like Ollama, heavy transformer models), and unoptimized multi-process workers that consume several gigabytes of memory, leading to severe swap thrashing, system unresponsiveness, or process termination by the Linux OOM (Out-Of-Memory) killer.

## Decision
1. **Lightweight Core**:
   - Footprint's core extraction, matching, and discovery algorithms must be implemented in lightweight Python, utilizing efficient data structures and generators.
   - The primary search workflow (Reverse Comment Search) must operate deterministically without requiring a running local LLM.
2. **Deterministic Processing Over AI Dependencies**:
   - While inherited Osintgram code included optional Ollama integrations, footprint treats LLMs as strictly optional plugins rather than mandatory core dependencies.
   - Core discovery and matching must never fail or block because an LLM is offline or not installed.
3. **Efficient I/O & Caching**:
   - Shortcode decoding must be performed locally using base64 math without making network requests.
   - SQLite (`cache/requests.sqlite3`) is used for caching HTTP responses, avoiding memory-hungry in-RAM caches.
4. **Lean Testing**:
   - Test suites must run quickly with minimal memory footprint, utilizing mocks rather than heavyweight emulator sessions.

## Consequences
- Fast, responsive execution on 4 GB RAM systems without swap freezing.
- Lower complexity, fewer moving parts, and zero external GPU or inference server prerequisites.
- Footprint remains accessible on lightweight laptops, low-cost virtual private servers (VPS), and edge hardware.
