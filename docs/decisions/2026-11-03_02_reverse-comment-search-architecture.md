# ADR 02: Reverse Comment Search Architecture & Truthful Provenance

**Date:** 2026-11-03  
**Status:** Accepted  

---

## Context
A major technical challenge in social media intelligence is discovering where an account has commented across the platform. Instagram does not expose a global public query such as "find all comments written by @username".

Tools that claim to offer "exhaustive" comment search across Instagram either rely on illegal credential-harvesting botnets or make false marketing claims.

We need an architecture that realistically discovers candidate public posts and Reels, inspects them cleanly, verifies comment authors, and accurately reports findings without ever claiming false completeness.

## Decision
1. **Four-Stage Pipeline**: Decouple the operation into distinct sequential steps:
   - **Stage 1 (Discovery)**: Harvest candidate posts and Reels where the target may have commented (via search engine indexing dorks, community hashtags, location tags, user mentions, or user-supplied post lists).
   - **Stage 2 (Comment Extraction)**: Retrieve comments from accessible candidate posts, resolving shortcodes to media IDs locally where possible.
   - **Stage 3 (Author Matching)**: Perform exact username matching on the comment `author` field, strictly ignoring mentions inside the text.
   - **Stage 4 (Presentation & Export)**: Present verified matches with full discovery source and timestamp metadata.
2. **Explicit Verification Taxonomy**: Results must always be categorized into:
   - `Discovered Candidates` (raw potential leads)
   - `Inspected Posts` (successfully accessed and checked)
   - `Verified Matches` (confirmed comment authored by target)
   - `Unavailable / Failed` (posts deleted, private, or blocked)
3. **Never Claim Exhaustive Coverage**: The platform and documentation will explicitly state that discovery relies on public heuristics and cannot guarantee 100% platform-wide comment enumeration.

## Consequences
- High-fidelity, auditable results that investigators can defend in court or research.
- Clear separation between discovery heuristics and comment verification logic.
- Modular discovery providers can be added or improved without impacting comment extraction or matching.
