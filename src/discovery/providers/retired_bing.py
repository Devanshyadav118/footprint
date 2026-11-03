"""Retired Microsoft Bing Search API provider stub.

Notice: Microsoft permanently retired the Bing Search APIs on August 11, 2025.
Official retirement notice:
https://learn.microsoft.com/en-us/lifecycle/announcements/bing-search-api-retirement

This stub is retained solely to record historical lineage and to prevent accidental
selection or unhandled exceptions if the legacy 'bing' provider name is requested.
"""
from __future__ import annotations

from typing import Any, List, Optional, Tuple

from src.discovery.base import BaseDiscoveryProvider, DiscoveryProviderError
from src.discovery.models import CandidatePost


class RetiredBingProvider(BaseDiscoveryProvider):
    """Permanently disabled stub for the retired Microsoft Bing Search API."""

    @property
    def name(self) -> str:
        return "bing"

    @property
    def description(self) -> str:
        return (
            "Microsoft Bing Search API (Retired: permanently discontinued by Microsoft "
            "on August 11, 2025)."
        )

    @property
    def is_retired(self) -> bool:
        return True

    def is_available(self) -> Tuple[bool, str]:
        return (
            False,
            "Retired: Microsoft Bing Search APIs were permanently retired on August 11, 2025 "
            "and are no longer operational.",
        )

    def search(
        self,
        target_username: str,
        limit: Optional[int] = None,
        **kwargs: Any,
    ) -> List[CandidatePost]:
        raise DiscoveryProviderError(
            self.name,
            "Microsoft Bing Search API was permanently retired on August 11, 2025 "
            "and cannot be used for candidate post discovery.",
        )
