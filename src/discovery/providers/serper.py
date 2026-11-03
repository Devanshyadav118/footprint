"""Serper Google Search API discovery provider for Footprint.

Uses Serper's official Google Search API (https://serper.dev/) via direct HTTP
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

SERPER_ENDPOINT = "https://google.serper.dev/search"


class SerperSearchProvider(BaseDiscoveryProvider):
    """Discovery provider using Serper's Google Search API via direct HTTP."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        timeout_seconds: float = 8.0,
        name: str = "serper",
    ):
        self._name = name
        self.api_key = api_key or os.getenv("SERPER_API_KEY")
        self.timeout = timeout_seconds
        self.last_metrics: Optional[ProviderMetrics] = None

        if not self.api_key:
            self._load_from_credentials_file()

    def _load_from_credentials_file(self, path: str = "config/credentials.ini") -> None:
        try:
            parser = configparser.ConfigParser(interpolation=None)
            if os.path.exists(path):
                parser.read(path)
                if parser.has_section("Serper"):
                    self.api_key = self.api_key or parser.get("Serper", "api_key", fallback=None)
        except Exception as e:
            logger.debug("Could not read credentials file %s: %s", path, e)

    @property
    def name(self) -> str:
        return self._name

    @property
    def description(self) -> str:
        return "Serper Google Search API for indexed Instagram posts and Reels."

    def is_available(self) -> Tuple[bool, str]:
        if not self.api_key:
            return False, "Missing SERPER_API_KEY environment variable or config"
        return True, "Ready (Serper Search API configured)"

    def search(
        self,
        target_username: str,
        limit: Optional[int] = 10,
        **kwargs: Any,
    ) -> List[CandidatePost]:
        """Discovers candidate posts via Serper Google Search API.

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
            "X-API-KEY": self.api_key,
            "Content-Type": "application/json",
        }

        for query in queries:
            if len(candidates) >= max_items:
                break

            items_to_fetch = min(max_items - len(candidates), 20)
            payload = {
                "q": query,
                "num": items_to_fetch,
            }

            metrics.queries_executed += 1
            try:
                with httpx.Client(timeout=self.timeout) as client:
                    resp = client.post(SERPER_ENDPOINT, headers=headers, json=payload)

                if resp.status_code in (401, 403):
                    metrics.errors.append(f"HTTP {resp.status_code} Auth failure")
                    raise DiscoveryProviderError(
                        self.name,
                        f"Serper API authentication failed (HTTP {resp.status_code}): check SERPER_API_KEY",
                    )
                if resp.status_code == 429:
                    metrics.rate_limited = True
                    metrics.errors.append("HTTP 429 Rate limited")
                    raise DiscoveryProviderError(self.name, "Serper API rate limit exceeded (HTTP 429)")
                if resp.status_code != 200:
                    metrics.errors.append(f"HTTP {resp.status_code}")
                    raise DiscoveryProviderError(
                        self.name,
                        f"Serper API returned HTTP {resp.status_code}: {resp.text}",
                    )

                try:
                    data = resp.json()
                except Exception as json_err:
                    metrics.errors.append("Invalid JSON")
                    raise DiscoveryProviderError(
                        self.name,
                        f"Serper API returned malformed JSON: {json_err}",
                        json_err,
                    )

            except httpx.TimeoutException as e:
                metrics.errors.append("Timeout")
                raise DiscoveryProviderError(self.name, f"Serper API request timed out: {e}", e)
            except httpx.RequestError as e:
                metrics.errors.append(f"Network error: {e}")
                raise DiscoveryProviderError(self.name, f"Network error contacting Serper API: {e}", e)

            organic_results = data.get("organic", [])
            metrics.raw_results_returned += len(organic_results)

            for item in organic_results:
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
                        "position": item.get("position"),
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
