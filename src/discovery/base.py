"""Base interface and exceptions for discovery providers."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional, Tuple

from src.discovery.models import CandidatePost


class DiscoveryError(Exception):
    """Base exception for discovery operations."""


class DiscoveryProviderError(DiscoveryError):
    """Raised when an individual discovery provider fails."""
    def __init__(self, provider_name: str, message: str, original_exception: Optional[Exception] = None):
        super().__init__(f"Provider '{provider_name}' error: {message}")
        self.provider_name = provider_name
        self.original_exception = original_exception


class BaseDiscoveryProvider(ABC):
    """Abstract base class that every discovery provider must implement."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Unique identifier name for this discovery provider."""
        pass

    @property
    @abstractmethod
    def description(self) -> str:
        """Human-readable description of how this provider discovers candidates."""
        pass

    @property
    def is_deprecated(self) -> bool:
        """True if the provider API is scheduled for discontinuation or closed to new customers."""
        return False

    @property
    def is_retired(self) -> bool:
        """True if the provider API has been discontinued/retired and is no longer operational."""
        return False

    @abstractmethod
    def is_available(self) -> Tuple[bool, str]:
        """Checks if the provider is configured and operational.

        Returns:
            Tuple of (is_ready, status_reason).
            If not ready, status_reason explains why (e.g., missing API key, retired).
        """
        pass

    @abstractmethod
    def search(
        self,
        target_username: str,
        limit: Optional[int] = None,
        **kwargs: Any
    ) -> List[CandidatePost]:
        """Discovers candidate Instagram posts and Reels for target_username.

        Args:
            target_username: Normalized target account handle.
            limit: Maximum candidate URLs to return (if applicable).
            **kwargs: Provider-specific parameters (e.g. direct URLs).

        Returns:
            List of CandidatePost instances discovered by this provider.
        """
        pass
