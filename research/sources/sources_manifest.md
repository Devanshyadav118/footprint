# Research Sources Manifest

This document records technical documentation, API specifications, and research references relevant to footprint's development.

---

## 1. Instagram API & Shortcode Resolution

- **Instagram Shortcode Base64 Algorithm**:
  - Instagram post and Reel URLs encode their 64-bit numeric media ID (`pk`) in base64 URL-safe format:
    Alphabet: `ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_`
  - Formula: $\text{pk} = \sum_{i=0}^{N-1} \text{char\_val} \times 64^{N-1-i}$ for the first 11 characters of the shortcode.
  - Implemented locally in `src/osint_service.py` (`_pk_from_shortcode`), enabling zero-cost local conversion of `/p/` and `/reel/` URLs to media IDs without network requests.

- **Instagrapi Documentation & Capabilities**:
  - Unofficial Instagram Private API client for Python: [https://github.com/subzeroid/instagrapi](https://github.com/subzeroid/instagrapi).
  - Relevant methods:
    - `media_comments_chunk(media_id, max_amount, min_id)`: cursor-paginated comment retrieval.
    - `user_medias_paginated_v1(user_id, amount, end_cursor)`: post/feed pagination.
    - `cl.load_settings(path)` / `cl.dump_settings(path)`: session persistence.

---

## 2. Public Search Dorking for Candidate Comments

- **Indexed Instagram Comment Patterns**:
  - Search engines index public Instagram pages, including comment excerpts, captions, and author snippets.
  - Search operators:
    - `site:instagram.com/p/ "@target_username"`
    - `site:instagram.com/reel/ "@target_username"`
    - `site:instagram.com/p/ intext:"target_username"`
  - Limitations: Search engine indexing is heuristic and non-exhaustive, but provides a high-value source of candidate posts.
