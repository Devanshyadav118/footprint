"""Google Custom Search JSON API discovery provider (Deprecated).

Notice: Google Custom Search JSON API is closed to new customers and scheduled
for discontinuation on January 1, 2027.
Official announcement: https://developers.google.com/custom-search/v1/overview

This module is isolated so that it can be cleanly removed upon sunset without
affecting the rest of the Footprint Discovery Engine.
"""
from __future__ import annotations

import configparser
import logging
import os
import time
from typing import Any, Dict, List, Optional, Tuple

import httpx

from src.discovery.base import BaseDiscoveryProvider, DiscoveryProviderError
from src.discovery.models import CandidatePost, DiscoveryProvenance, ProviderMetrics
from src.discovery.normalizer import InvalidInstagramUrlError, normalize_instagram_url, normalize_username

logger = logging.getLogger(__name__)

GOOGLE_CUSTOM_SEARCH_ENDPOINT = "https://www.googleapis.com/customsearch/v1"


class GoogleCustomSearchProvider(BaseDiscoveryProvider):
    """Deprecated discovery provider for legacy Google Custom Search JSON API accounts."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        cx: Optional[str] = None,
        timeout_seconds: float = 8.0,
        name: str = "google_custom_search",
    ):
        self._name = name
        self.api_key = api_key or os.getenv("GOOGLE_SEARCH_API_KEY")
        self.cx = cx or os.getenv("GOOGLE_SEARCH_CX")
        self.timeout = timeout_seconds
        self.last_metrics: Optional[ProviderMetrics] = None

        if not (self.api_key and self.cx):
            self._load_from_credentials_file()

    def _load_from_credentials_file(self, path: str = "config/credentials.ini") -> None:
        try:
            parser = configparser.ConfigParser(interpolation=None)
            if os.path.exists(path):
                parser.read(path)
                if parser.has_section("GoogleSearch"):
                    self.api_key = self.api_key or parser.get("GoogleSearch", "api_key", fallback=None)
                    self.cx = self.cx or parser.get("GoogleSearch", "cx", fallback=None)
        except Exception as e:
            logger.debug("Could not read credentials file %s: %s", path, e)

    @property
    def name(self) -> str:
        return self._name

    @property
    def description(self) -> str:
        return "Google Custom Search JSON API (Deprecated: closed to new customers, sunsets Jan 1, 2027)."

    @property
    def is_deprecated(self) -> bool:
        return True

    def is_available(self) -> Tuple[bool, str]:
        if not self.api_key or not self.cx:
            return (
                False,
                "Deprecated & Unconfigured: Google Custom Search JSON API is closed to new customers "
                "(scheduled sunset January 1, 2027). Missing GOOGLE_SEARCH_API_KEY or GOOGLE_SEARCH_CX.",
            )
        return (
            True,
            "Deprecated: Google Custom Search JSON API is configured but closed to new customers "
            "and scheduled for discontinuation on January 1, 2027.",
        )

    def search(
        self,
        target_username: str,
        limit: Optional[int] = 10,
        **kwargs: Any,
    ) -> List[CandidatePost]:
        """Discovers candidate posts via Google Custom Search JSON API for existing accounts."""
        is_ready, reason = self.is_available()
        if not is_ready:
            raise DiscoveryProviderError(self.name, f"Provider not operational: {reason}")

        logger.warning(
            "Using deprecated discovery provider '%s'. The Google Custom Search JSON API "
            "will be discontinued on Jan 1, 2027.",
            self.name,
        )

        norm_user = normalize_username(target_username)
        max_items = limit or 10

        metrics = ProviderMetrics(provider_name=self.name)
        start_time = time.perf_counter()

        queries = [
            f'site:instagram.com/p/ "{norm_user}"',
            f'site:instagram.com/reel/ "{norm_user}"',
        ]

        candidates: List[CandidatePost] = []
        seen_shortcodes = set()

        for query in queries:
            if len(candidates) >= max_items:
                break

            items_to_fetch = min(max_items - len(candidates), 10)
            params = {
                "key": self.api_key,
                "cx": self.cx,
                "q": query,
                "num": items_to_fetch,
            }

            metrics.queries_executed += 1
            try:
                with httpx.Client(timeout=self.timeout) as client:
                    resp = client.get(GOOGLE_CUSTOM_SEARCH_ENDPOINT, params=params)

                if resp.status_code in (401, 403):
                    metrics.errors.append(f"HTTP {resp.status_code} Auth failure")
                    raise DiscoveryProviderError(
                        self.name,
                        f"Google Custom Search API auth failed (HTTP {resp.status_code}): check API key and CX",
                    )
                if resp.status_code == 429:
                    metrics.rate_limited = True
                    metrics.errors.append("HTTP 429 Rate limited")
                    raise DiscoveryProviderError(
                        self.name,
                        "Google Custom Search API quota or rate limit exceeded (HTTP 429)",
                    )
                if resp.status_code != 200:
                    metrics.errors.append(f"HTTP {resp.status_code}")
                    raise DiscoveryProviderError(
                        self.name,
                        f"Google Custom Search API returned HTTP {resp.status_code}: {resp.text}",
                    )

                try:
                    data = resp.json()
                except Exception as json_err:
                    metrics.errors.append("Invalid JSON")
                    raise DiscoveryProviderError(
                        self.name,
                        f"Google Custom Search API returned malformed JSON: {json_err}",
                        json_err,
                    )

            except httpx.TimeoutException as e:
                metrics.errors.append("Timeout")
                raise DiscoveryProviderError(self.name, f"Google Custom Search API timed out: {e}", e)
            except httpx.RequestError as e:
                metrics.errors.append(f"Network error: {e}")
                raise DiscoveryProviderError(self.name, f"Network error contacting Google Custom Search API: {e}", e)

            items = data.get("items", [])
            metrics.raw_results_returned += len(items)

            for item in items:
                raw_url = item.get("link", "")
                try:
                    canonical_url, shortcode, content_type = normalize_instagram_url(raw_url)
                    metrics.valid_instagram_urls += 1
                except InvalidInstagramUrlError:
                    metrics.invalid_urls += 1
                    continue

                if shortcode in seen_shortcodes:
                    metrics.duplicate_results += 1
                    continue
                seen_shortcodes.add(shortcode)

                candidate = CandidatePost(
                    target_username=norm_user,
                    post_url=canonical_url,
                    original_url=raw_url,
                    shortcode=shortcode,
                    content_type=content_type,
                    discovery_provider=self.name,
                    discovery_query=query,
                    metadata={
                        "search_title": item.get("title", ""),
                        "search_snippet": item.get("snippet", ""),
                        "engine": self.name,
                        "deprecated": True,
                    },
                    provenance=[
                        DiscoveryProvenance(
                            provider_name=self.name,
                            query=query,
                            raw_url=raw_url,
                        )
                    ],
                )
                candidates.append(candidate)

                if len(candidates) >= max_items:
                    break

        metrics.unique_candidate_posts = len(candidates)
        metrics.latency_ms = round((time.perf_counter() - start_time) * 1000, 2)
        self.last_metrics = metrics
        return candidates
