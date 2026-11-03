"""Footprint Discovery Engine package."""
from src.discovery.base import BaseDiscoveryProvider, DiscoveryError, DiscoveryProviderError
from src.discovery.manager import DiscoveryManager
from src.discovery.models import (
    CandidatePost,
    ContentType,
    DiscoveryProvenance,
    DiscoveryResult,
    DiscoveryStatus,
    InspectionStatus,
    Investigation,
    ProviderMetrics,
)
from src.discovery.normalizer import (
    InvalidInstagramUrlError,
    InvalidUsernameError,
    NormalizationError,
    normalize_instagram_url,
    normalize_username,
)
from src.discovery.providers.brave_search import BraveSearchProvider
from src.discovery.providers.direct_input import DirectInputProvider
from src.discovery.providers.exa_search import ExaSearchProvider
from src.discovery.providers.google_custom_search import GoogleCustomSearchProvider
from src.discovery.providers.mock_provider import MockDiscoveryProvider
from src.discovery.providers.retired_bing import RetiredBingProvider
from src.discovery.providers.serper import SerperSearchProvider
from src.discovery.providers.search_engine import (
    BingWebSearchBackend,
    GoogleProgrammableSearchBackend,
    SearchEngineBackend,
    SearchEngineDiscoveryProvider,
)
from src.discovery.storage import DiscoveryStorage

__all__ = [
    "BaseDiscoveryProvider",
    "DiscoveryError",
    "DiscoveryProviderError",
    "DiscoveryManager",
    "DiscoveryStorage",
    "CandidatePost",
    "ContentType",
    "DiscoveryProvenance",
    "DiscoveryResult",
    "DiscoveryStatus",
    "InspectionStatus",
    "Investigation",
    "ProviderMetrics",
    "NormalizationError",
    "InvalidUsernameError",
    "InvalidInstagramUrlError",
    "normalize_username",
    "normalize_instagram_url",
    "DirectInputProvider",
    "BraveSearchProvider",
    "SerperSearchProvider",
    "ExaSearchProvider",
    "GoogleCustomSearchProvider",
    "RetiredBingProvider",
    "MockDiscoveryProvider",
    "SearchEngineDiscoveryProvider",
    "SearchEngineBackend",
    "GoogleProgrammableSearchBackend",
    "BingWebSearchBackend",
]
