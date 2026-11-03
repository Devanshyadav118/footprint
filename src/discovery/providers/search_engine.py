"""Search Engine Discovery Provider Facade.

Maintains backwards compatibility for the generic search_engine provider while
delegating to modern HTTP search providers (Brave, Serper, Exa) and deprecated/retired adapters.
"""
from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional, Tuple

from src.discovery.base import BaseDiscoveryProvider, DiscoveryProviderError
from src.discovery.models import CandidatePost
from src.discovery.providers.brave_search import BraveSearchProvider
from src.discovery.providers.google_custom_search import GoogleCustomSearchProvider
from src.discovery.providers.retired_bing import RetiredBingProvider
from src.discovery.providers.serper import SerperSearchProvider

logger = logging.getLogger(__name__)


class SearchEngineBackend(ABC):
    """Abstract interface for legacy search engine API backends."""

    @property
    @abstractmethod
    def engine_name(self) -> str:
        pass

    @abstractmethod
    def is_configured(self) -> Tuple[bool, str]:
        pass

    @abstractmethod
    def execute_search(self, query: str, limit: int = 10) -> List[Dict[str, Any]]:
        pass


class GoogleProgrammableSearchBackend(SearchEngineBackend):
    """Legacy adapter for Google Custom Search JSON API (Deprecated)."""

    def __init__(self, api_key: Optional[str] = None, cx: Optional[str] = None, timeout_seconds: float = 8.0):
        self._provider = GoogleCustomSearchProvider(api_key=api_key, cx=cx, timeout_seconds=timeout_seconds)

    @property
    def engine_name(self) -> str:
        return "google_programmable_search"

    def is_configured(self) -> Tuple[bool, str]:
        return self._provider.is_available()

    def execute_search(self, query: str, limit: int = 10) -> List[Dict[str, Any]]:
        # Forward via provider's search
        raise NotImplementedError("Direct execute_search on backend is deprecated; use provider.search()")


class BingWebSearchBackend(SearchEngineBackend):
    """Legacy stub for retired Microsoft Bing API."""

    def __init__(self, *args, **kwargs):
        self._retired = RetiredBingProvider()

    @property
    def engine_name(self) -> str:
        return "bing_web_search"

    def is_configured(self) -> Tuple[bool, str]:
        return (
            False,
            "Retired: Microsoft Bing Search APIs were permanently retired on August 11, 2025.",
        )

    def execute_search(self, query: str, limit: int = 10) -> List[Dict[str, Any]]:
        raise DiscoveryProviderError(
            self.engine_name,
            "Microsoft Bing Search API is retired as of August 11, 2025 and cannot be used.",
        )


class SearchEngineDiscoveryProvider(BaseDiscoveryProvider):
    """Generic search engine discovery provider facade.

    Automatically delegates to the highest-priority configured search provider:
    1. Brave Search (recommended modern provider)
    2. Serper Google Search
    3. Google Custom Search (deprecated)
    """

    def __init__(
        self,
        backend: Optional[Any] = None,
        name: str = "search_engine",
    ):
        self._name = name
        self._delegate: BaseDiscoveryProvider

        if backend is not None:
            # If legacy Google backend passed
            if isinstance(backend, GoogleProgrammableSearchBackend):
                self._delegate = backend._provider
            elif isinstance(backend, BingWebSearchBackend):
                self._delegate = backend._retired
            else:
                self._delegate = BraveSearchProvider()
        else:
            # Auto-detect best configured provider
            brave = BraveSearchProvider()
            serper = SerperSearchProvider()
            google = GoogleCustomSearchProvider()

            if brave.is_available()[0]:
                self._delegate = brave
            elif serper.is_available()[0]:
                self._delegate = serper
            elif google.is_available()[0]:
                self._delegate = google
            else:
                self._delegate = brave  # default unconfigured

    @property
    def name(self) -> str:
        return self._name

    @property
    def description(self) -> str:
        return f"Generic search engine facade (active delegate: {self._delegate.name})."

    @property
    def delegate(self) -> BaseDiscoveryProvider:
        return self._delegate

    def is_available(self) -> Tuple[bool, str]:
        return self._delegate.is_available()

    def search(
        self,
        target_username: str,
        limit: Optional[int] = 10,
        **kwargs: Any,
    ) -> List[CandidatePost]:
        return self._delegate.search(target_username=target_username, limit=limit, **kwargs)
