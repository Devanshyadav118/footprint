"""Brave Search API discovery provider for Footprint.

Uses Brave's official Web Search API (https://api.search.brave.com/) via direct HTTP
to find publicly indexed Instagram posts and Reels.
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

BRAVE_SEARCH_ENDPOINT = "https://api.search.brave.com/res/v1/web/search"


class BraveSearchProvider(BaseDiscoveryProvider):
    """Discovery provider using Brave's official Search API via direct HTTP."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        timeout_seconds: float = 8.0,
        name: str = "brave",
    ):
        self._name = name
        self.api_key = api_key or os.getenv("BRAVE_SEARCH_API_KEY")
        self.timeout = timeout_seconds
        self.last_metrics: Optional[ProviderMetrics] = None

        if not self.api_key:
            self._load_from_credentials_file()

    def _load_from_credentials_file(self, path: str = "config/credentials.ini") -> None:
        try:
            parser = configparser.ConfigParser(interpolation=None)
            if os.path.exists(path):
                parser.read(path)
                if parser.has_section("BraveSearch"):
                    self.api_key = self.api_key or parser.get("BraveSearch", "api_key", fallback=None)
        except Exception as e:
            logger.debug("Could not read credentials file %s: %s", path, e)

    @property
    def name(self) -> str:
        return self._name

    @property
    def description(self) -> str:
        return "Brave Search API for indexed Instagram posts and Reels."

    def is_available(self) -> Tuple[bool, str]:
        if not self.api_key:
            return False, "Missing BRAVE_SEARCH_API_KEY environment variable or config"
        return True, "Ready (Brave Search API configured)"

    def search(
        self,
        target_username: str,
        limit: Optional[int] = 10,
        **kwargs: Any,
    ) -> List[CandidatePost]:
        """Discovers candidate posts via Brave Search API.

        Queries explore:
        1. Posts: site:instagram.com/p/ "<username>"
        2. Reels: site:instagram.com/reel/ "<username>"

        Note: Search index mentions establish that the username appeared on the page,
        not that the account authored a comment. Results are candidate leads only.
        """
        is_ready, reason = self.is_available()
        if not is_ready:
            raise DiscoveryProviderError(self.name, f"Provider not configured: {reason}")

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

        headers = {
            "Accept": "application/json",
            "Accept-Encoding": "gzip",
            "X-Subscription-Token": self.api_key,
        }

        for query in queries:
            if len(candidates) >= max_items:
                break

            items_to_fetch = min(max_items - len(candidates), 20)
            params = {
                "q": query,
                "count": items_to_fetch,
            }

            metrics.queries_executed += 1
            try:
                with httpx.Client(timeout=self.timeout) as client:
                    resp = client.get(BRAVE_SEARCH_ENDPOINT, headers=headers, params=params)

                if resp.status_code in (401, 403):
                    metrics.errors.append(f"HTTP {resp.status_code} Auth failure")
                    raise DiscoveryProviderError(
                        self.name,
                        f"Brave Search API authentication failed (HTTP {resp.status_code}): check BRAVE_SEARCH_API_KEY",
                    )
                if resp.status_code == 429:
                    metrics.rate_limited = True
                    metrics.errors.append("HTTP 429 Rate limited")
                    raise DiscoveryProviderError(self.name, "Brave Search API rate limit exceeded (HTTP 429)")
                if resp.status_code != 200:
                    metrics.errors.append(f"HTTP {resp.status_code}")
                    raise DiscoveryProviderError(
                        self.name,
                        f"Brave Search API returned HTTP {resp.status_code}: {resp.text}",
                    )

                try:
                    data = resp.json()
                except Exception as json_err:
                    metrics.errors.append("Invalid JSON")
                    raise DiscoveryProviderError(
                        self.name,
                        f"Brave Search API returned malformed JSON: {json_err}",
                        json_err,
                    )

            except httpx.TimeoutException as e:
                metrics.errors.append("Timeout")
                raise DiscoveryProviderError(self.name, f"Brave Search API request timed out: {e}", e)
            except httpx.RequestError as e:
                metrics.errors.append(f"Network error: {e}")
                raise DiscoveryProviderError(self.name, f"Network error contacting Brave Search API: {e}", e)

            web_results = data.get("web", {}).get("results", [])
            metrics.raw_results_returned += len(web_results)

            for item in web_results:
                raw_url = item.get("url", "")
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
                        "search_snippet": item.get("description", ""),
                        "engine": self.name,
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
