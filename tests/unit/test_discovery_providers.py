"""Unit tests for Footprint Discovery providers."""
import pytest
import httpx

from src.discovery.base import DiscoveryProviderError
from src.discovery.models import ContentType
from src.discovery.providers.brave_search import BraveSearchProvider
from src.discovery.providers.direct_input import DirectInputProvider
from src.discovery.providers.exa_search import ExaSearchProvider
from src.discovery.providers.google_custom_search import GoogleCustomSearchProvider
from src.discovery.providers.mock_provider import MockDiscoveryProvider
from src.discovery.providers.retired_bing import RetiredBingProvider
from src.discovery.providers.search_engine import SearchEngineDiscoveryProvider
from src.discovery.providers.serper import SerperSearchProvider


class TestDirectInputProvider:
    def test_direct_input_valid_urls(self):
        provider = DirectInputProvider()
        urls = [
            "https://www.instagram.com/p/C11111/",
            "https://www.instagram.com/reel/C22222/",
            "C33333",
        ]
        candidates = provider.search("target_user", urls=urls)

        assert len(candidates) == 3
        assert candidates[0].shortcode == "C11111"
        assert candidates[0].content_type == ContentType.POST
        assert candidates[0].target_username == "target_user"
        assert candidates[1].shortcode == "C22222"
        assert candidates[1].content_type == ContentType.REEL
        assert candidates[2].shortcode == "C33333"

    def test_direct_input_filters_invalid_and_duplicates(self):
        provider = DirectInputProvider()
        urls = [
            "https://www.instagram.com/p/CDUP123/",
            "https://twitter.com/invalid",
            "https://www.instagram.com/p/CDUP123/",  # duplicate
            "https://www.instagram.com/reel/CREEL456/",
            "not a valid url",
        ]
        candidates = provider.search("target_user", urls=urls)
        assert len(candidates) == 2
        assert {c.shortcode for c in candidates} == {"CDUP123", "CREEL456"}

    def test_direct_input_respects_limit(self):
        provider = DirectInputProvider()
        urls = [f"https://www.instagram.com/p/C{i:05d}/" for i in range(10)]
        candidates = provider.search("target_user", limit=3, urls=urls)
        assert len(candidates) == 3


class TestMockDiscoveryProvider:
    def test_mock_provider_success(self):
        provider = MockDiscoveryProvider()
        assert provider.is_available()[0] is True
        candidates = provider.search("target_user", limit=2)
        assert len(candidates) == 2
        assert candidates[0].target_username == "target_user"
        assert len(candidates[0].provenance) == 1

    def test_mock_provider_simulated_failure(self):
        provider = MockDiscoveryProvider(should_fail=True, failure_message="Backend timeout")
        assert provider.is_available()[0] is False
        with pytest.raises(DiscoveryProviderError, match="Backend timeout"):
            provider.search("target_user")


class TestBraveSearchProvider:
    def test_unconfigured(self):
        provider = BraveSearchProvider(api_key=None)
        assert provider.is_available()[0] is False
        with pytest.raises(DiscoveryProviderError, match="Provider not configured"):
            provider.search("target_user")

    def test_successful_search_and_metrics(self, monkeypatch):
        mock_data = {
            "web": {
                "results": [
                    {
                        "url": "https://www.instagram.com/p/C_BRAVE_1/",
                        "title": "Brave post",
                        "description": "Brave snippet",
                    },
                    {
                        "url": "https://www.instagram.com/reel/C_BRAVE_2/",
                        "title": "Brave reel",
                        "description": "Brave snippet reel",
                    },
                    {
                        "url": "https://www.instagram.com/p/C_BRAVE_1/",  # duplicate
                        "title": "Duplicate",
                    },
                    {
                        "url": "https://www.instagram.com/explore/",  # invalid post URL
                        "title": "Explore",
                    },
                ]
            }
        }

        class MockResponse:
            status_code = 200
            def json(self):
                return mock_data

        class MockClient:
            def __init__(self, *args, **kwargs): pass
            def __enter__(self): return self
            def __exit__(self, *args): pass
            def get(self, url, headers=None, params=None): return MockResponse()

        monkeypatch.setattr(httpx, "Client", MockClient)

        provider = BraveSearchProvider(api_key="test_brave_key")
        assert provider.is_available()[0] is True

        candidates = provider.search("target_user", limit=5)
        assert len(candidates) == 2
        assert candidates[0].shortcode == "C_BRAVE_1"
        assert candidates[1].shortcode == "C_BRAVE_2"

        # Check metrics
        assert provider.last_metrics is not None
        assert provider.last_metrics.valid_instagram_urls >= 2
        assert provider.last_metrics.invalid_urls >= 1
        assert provider.last_metrics.duplicate_results >= 1

    def test_auth_failure(self, monkeypatch):
        class Mock401:
            status_code = 401
            text = "Unauthorized"

        class MockClient:
            def __init__(self, *args, **kwargs): pass
            def __enter__(self): return self
            def __exit__(self, *args): pass
            def get(self, *args, **kwargs): return Mock401()

        monkeypatch.setattr(httpx, "Client", MockClient)
        provider = BraveSearchProvider(api_key="bad_key")
        with pytest.raises(DiscoveryProviderError, match="authentication failed"):
            provider.search("target_user")

    def test_rate_limit(self, monkeypatch):
        class Mock429:
            status_code = 429
            text = "Rate limited"

        class MockClient:
            def __init__(self, *args, **kwargs): pass
            def __enter__(self): return self
            def __exit__(self, *args): pass
            def get(self, *args, **kwargs): return Mock429()

        monkeypatch.setattr(httpx, "Client", MockClient)
        provider = BraveSearchProvider(api_key="test_key")
        with pytest.raises(DiscoveryProviderError, match="rate limit exceeded"):
            provider.search("target_user")

    def test_timeout(self, monkeypatch):
        class MockTimeoutClient:
            def __init__(self, *args, **kwargs): pass
            def __enter__(self): return self
            def __exit__(self, *args): pass
            def get(self, *args, **kwargs):
                raise httpx.TimeoutException("Connection timed out")

        monkeypatch.setattr(httpx, "Client", MockClient := MockTimeoutClient)
        provider = BraveSearchProvider(api_key="test_key")
        with pytest.raises(DiscoveryProviderError, match="timed out"):
            provider.search("target_user")


class TestSerperSearchProvider:
    def test_unconfigured(self):
        provider = SerperSearchProvider(api_key=None)
        assert provider.is_available()[0] is False
        with pytest.raises(DiscoveryProviderError, match="Provider not configured"):
            provider.search("target_user")

    def test_successful_search(self, monkeypatch):
        mock_data = {
            "organic": [
                {
                    "title": "Serper post",
                    "link": "https://www.instagram.com/p/C_SERPER_1/",
                    "snippet": "Serper snippet",
                    "position": 1,
                },
                {
                    "title": "Serper reel",
                    "link": "https://www.instagram.com/reel/C_SERPER_2/",
                    "snippet": "Serper snippet 2",
                    "position": 2,
                },
            ]
        }

        class MockResponse:
            status_code = 200
            def json(self):
                return mock_data

        class MockClient:
            def __init__(self, *args, **kwargs): pass
            def __enter__(self): return self
            def __exit__(self, *args): pass
            def post(self, url, headers=None, json=None): return MockResponse()

        monkeypatch.setattr(httpx, "Client", MockClient)
        provider = SerperSearchProvider(api_key="test_serper_key")
        assert provider.is_available()[0] is True

        candidates = provider.search("target_user")
        assert len(candidates) == 2
        assert candidates[0].shortcode == "C_SERPER_1"
        assert candidates[1].shortcode == "C_SERPER_2"

    def test_auth_failure(self, monkeypatch):
        class Mock403:
            status_code = 403
            text = "Forbidden"

        class MockClient:
            def __init__(self, *args, **kwargs): pass
            def __enter__(self): return self
            def __exit__(self, *args): pass
            def post(self, *args, **kwargs): return Mock403()

        monkeypatch.setattr(httpx, "Client", MockClient)
        provider = SerperSearchProvider(api_key="bad_key")
        with pytest.raises(DiscoveryProviderError, match="authentication failed"):
            provider.search("target_user")


class TestExaSearchProvider:
    def test_unconfigured(self):
        provider = ExaSearchProvider(api_key=None)
        assert provider.is_available()[0] is False
        with pytest.raises(DiscoveryProviderError, match="Provider not configured"):
            provider.search("target_user")

    def test_successful_search(self, monkeypatch):
        mock_data = {
            "results": [
                {
                    "url": "https://www.instagram.com/p/C_EXA_1/",
                    "title": "Exa result",
                    "score": 0.95,
                },
                {
                    "url": "https://www.instagram.com/reel/C_EXA_2/",
                    "title": "Exa reel",
                    "score": 0.88,
                },
            ]
        }

        class MockResponse:
            status_code = 200
            def json(self):
                return mock_data

        class MockClient:
            def __init__(self, *args, **kwargs): pass
            def __enter__(self): return self
            def __exit__(self, *args): pass
            def post(self, url, headers=None, json=None):
                # Verify that keyword search was used, not generative
                assert json.get("type") == "keyword"
                assert "instagram.com" in json.get("includeDomains", [])
                return MockResponse()

        monkeypatch.setattr(httpx, "Client", MockClient)
        provider = ExaSearchProvider(api_key="test_exa_key")
        assert provider.is_available()[0] is True

        candidates = provider.search("target_user")
        assert len(candidates) == 2
        assert candidates[0].shortcode == "C_EXA_1"
        assert candidates[1].shortcode == "C_EXA_2"


class TestGoogleCustomSearchProvider:
    def test_deprecation_flag_and_status(self):
        provider = GoogleCustomSearchProvider(api_key=None, cx=None)
        assert provider.is_deprecated is True
        assert provider.is_available()[0] is False
        assert "Deprecated" in provider.is_available()[1]

        configured_provider = GoogleCustomSearchProvider(api_key="key", cx="cx")
        assert configured_provider.is_deprecated is True
        assert configured_provider.is_available()[0] is True
        assert "Deprecated" in configured_provider.is_available()[1]


class TestRetiredBingProvider:
    def test_bing_is_retired_and_cannot_search(self):
        provider = RetiredBingProvider()
        assert provider.is_retired is True
        ready, reason = provider.is_available()
        assert ready is False
        assert "August 11, 2025" in reason

        with pytest.raises(DiscoveryProviderError, match="permanently retired"):
            provider.search("target_user")
