"""Extensible Search Engine Discovery Provider.

Queries public search engine APIs (e.g. Google Programmable Search, Bing Web Search)
to identify publicly indexed Instagram posts and Reels associated with a target username.
"""
from __future__ import annotations

import configparser
import logging
import os
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import quote_plus

import httpx

from src.discovery.base import BaseDiscoveryProvider, DiscoveryProviderError
from src.discovery.models import CandidatePost, ContentType, DiscoveryProvenance
from src.discovery.normalizer import InvalidInstagramUrlError, normalize_instagram_url, normalize_username

logger = logging.getLogger(__name__)


class SearchEngineBackend(ABC):
    """Abstract interface for specific search engine API backends."""

    @property
    @abstractmethod
    def engine_name(self) -> str:
        pass

    @abstractmethod
    def is_configured(self) -> Tuple[bool, str]:
        pass

    @abstractmethod
    def execute_search(self, query: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Executes a search query and returns raw item dicts with at least 'url', 'title', 'snippet'."""
        pass


class GoogleProgrammableSearchBackend(SearchEngineBackend):
    """Google Custom Search JSON API backend."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        cx: Optional[str] = None,
        timeout_seconds: float = 8.0,
    ):
        self.api_key = api_key or os.getenv("GOOGLE_SEARCH_API_KEY")
        self.cx = cx or os.getenv("GOOGLE_SEARCH_CX")
        self.timeout = timeout_seconds

        # Also check config/credentials.ini if not in env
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
    def engine_name(self) -> str:
        return "google_programmable_search"

    def is_configured(self) -> Tuple[bool, str]:
        if not self.api_key:
            return False, "Missing GOOGLE_SEARCH_API_KEY environment variable or config"
        if not self.cx:
            return False, "Missing GOOGLE_SEARCH_CX search engine ID environment variable or config"
        return True, "Ready (Google Programmable Search configured)"

    def execute_search(self, query: str, limit: int = 10) -> List[Dict[str, Any]]:
        configured, reason = self.is_configured()
        if not configured:
            raise DiscoveryProviderError(self.engine_name, reason)

        url = "https://www.googleapis.com/customsearch/v1"
        params = {
            "key": self.api_key,
            "cx": self.cx,
            "q": query,
            "num": min(max(1, limit), 10),  # Google API max per request is 10
        }

        try:
            with httpx.Client(timeout=self.timeout) as client:
                resp = client.get(url, params=params)
                if resp.status_code == 429:
                    raise DiscoveryProviderError(self.engine_name, "Google Search API quota or rate limit exceeded (HTTP 429)")
                if resp.status_code != 200:
                    raise DiscoveryProviderError(self.engine_name, f"Google Search API returned HTTP {resp.status_code}: {resp.text}")
                data = resp.json()
        except httpx.RequestError as e:
            raise DiscoveryProviderError(self.engine_name, f"Network error contacting Google Search API: {e}", e)

        items = data.get("items", [])
        results = []
        for item in items:
            link = item.get("link")
            if link:
                results.append({
                    "url": link,
                    "title": item.get("title", ""),
                    "snippet": item.get("snippet", ""),
                })
        return results


class BingWebSearchBackend(SearchEngineBackend):
    """Bing Web Search API backend."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        endpoint: str = "https://api.bing.microsoft.com/v7.0/search",
        timeout_seconds: float = 8.0,
    ):
        self.api_key = api_key or os.getenv("BING_SEARCH_API_KEY")
        self.endpoint = endpoint
        self.timeout = timeout_seconds

        if not self.api_key:
            self._load_from_credentials_file()

    def _load_from_credentials_file(self, path: str = "config/credentials.ini") -> None:
        try:
            parser = configparser.ConfigParser(interpolation=None)
            if os.path.exists(path):
                parser.read(path)
                if parser.has_section("BingSearch"):
                    self.api_key = self.api_key or parser.get("BingSearch", "api_key", fallback=None)
        except Exception as e:
            logger.debug("Could not read credentials file %s: %s", path, e)

    @property
    def engine_name(self) -> str:
        return "bing_web_search"

    def is_configured(self) -> Tuple[bool, str]:
        if not self.api_key:
            return False, "Missing BING_SEARCH_API_KEY environment variable or config"
        return True, "Ready (Bing Web Search configured)"

    def execute_search(self, query: str, limit: int = 10) -> List[Dict[str, Any]]:
        configured, reason = self.is_configured()
        if not configured:
            raise DiscoveryProviderError(self.engine_name, reason)

        headers = {"Ocp-Apim-Subscription-Key": self.api_key}
        params = {"q": query, "count": min(max(1, limit), 50)}

        try:
            with httpx.Client(timeout=self.timeout) as client:
                resp = client.get(self.endpoint, headers=headers, params=params)
                if resp.status_code == 429:
                    raise DiscoveryProviderError(self.engine_name, "Bing Search API rate limit exceeded (HTTP 429)")
                if resp.status_code != 200:
                    raise DiscoveryProviderError(self.engine_name, f"Bing Search API returned HTTP {resp.status_code}: {resp.text}")
                data = resp.json()
        except httpx.RequestError as e:
            raise DiscoveryProviderError(self.engine_name, f"Network error contacting Bing Search API: {e}", e)

        web_pages = data.get("webPages", {}).get("value", [])
        results = []
        for item in web_pages:
            url = item.get("url")
            if url:
                results.append({
                    "url": url,
                    "title": item.get("name", ""),
                    "snippet": item.get("snippet", ""),
                })
        return results


class SearchEngineDiscoveryProvider(BaseDiscoveryProvider):
    """High-level discovery provider orchestrating search engine dork queries."""

    def __init__(
        self,
        backend: Optional[SearchEngineBackend] = None,
        name: str = "search_engine",
    ):
        self._name = name
        if backend is not None:
            self._backend = backend
        else:
            # Auto-detect available backend (prefer Google, fallback Bing)
            google = GoogleProgrammableSearchBackend()
            if google.is_configured()[0]:
                self._backend = google
            else:
                bing = BingWebSearchBackend()
                if bing.is_configured()[0]:
                    self._backend = bing
                else:
                    self._backend = google  # default unconfigured

    @property
    def name(self) -> str:
        return self._name

    @property
    def description(self) -> str:
        return f"Searches indexed Instagram posts via {self._backend.engine_name}."

    @property
    def backend(self) -> SearchEngineBackend:
        return self._backend

    def is_available(self) -> Tuple[bool, str]:
        return self._backend.is_configured()

    def search(
        self,
        target_username: str,
        limit: Optional[int] = 10,
        **kwargs: Any,
    ) -> List[CandidatePost]:
        """Discovers candidate posts via search queries.

        Queries explore:
        1. Posts mentioning the target: site:instagram.com/p/ "<username>"
        2. Reels mentioning the target: site:instagram.com/reel/ "<username>"

        Note: An indexed mention establishes that the username appeared on the
        page, NOT that the user authored a comment. Results are candidate leads.
        """
        is_ready, reason = self.is_available()
        if not is_ready:
            raise DiscoveryProviderError(self.name, f"Search engine not configured: {reason}")

        norm_user = normalize_username(target_username)
        max_items = limit or 10

        queries = [
            f'site:instagram.com/p/ "{norm_user}"',
            f'site:instagram.com/reel/ "{norm_user}"',
        ]

        candidates: List[CandidatePost] = []
        seen_shortcodes = set()

        for query in queries:
            if len(candidates) >= max_items:
                break

            items_to_fetch = max_items - len(candidates)
            try:
                raw_results = self._backend.execute_search(query, limit=items_to_fetch)
            except DiscoveryProviderError:
                raise
            except Exception as e:
                logger.error("Search query %r failed on backend %s: %s", query, self._backend.engine_name, e)
                raise DiscoveryProviderError(self.name, f"Query failed: {e}", e)

            for item in raw_results:
                raw_url = item.get("url", "")
                try:
                    canonical_url, shortcode, content_type = normalize_instagram_url(raw_url)
                except InvalidInstagramUrlError:
                    # Search engines might return profile pages, explore links, etc.
                    continue

                if shortcode in seen_shortcodes:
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
                        "engine": self._backend.engine_name,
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

        return candidates
