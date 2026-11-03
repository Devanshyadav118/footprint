"""Unit tests for Footprint Discovery providers."""
import pytest
import httpx

from src.discovery.base import DiscoveryProviderError
from src.discovery.models import ContentType
from src.discovery.providers.direct_input import DirectInputProvider
from src.discovery.providers.mock_provider import MockDiscoveryProvider
from src.discovery.providers.search_engine import (
    GoogleProgrammableSearchBackend,
    BingWebSearchBackend,
    SearchEngineDiscoveryProvider,
)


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


class TestSearchEngineDiscoveryProvider:
    def test_unconfigured_behavior(self):
        backend = GoogleProgrammableSearchBackend(api_key=None, cx=None)
        provider = SearchEngineDiscoveryProvider(backend=backend)
        assert provider.is_available()[0] is False

        with pytest.raises(DiscoveryProviderError, match="Search engine not configured"):
            provider.search("target_user")

    def test_google_backend_mocked_results(self, monkeypatch):
        mock_response_data = {
            "items": [
                {
                    "link": "https://www.instagram.com/p/C_GOOGLE_1/",
                    "title": "Post mentioning user",
                    "snippet": "User commented here...",
                },
                {
                    "link": "https://www.instagram.com/reel/C_GOOGLE_2/",
                    "title": "Reel mentioning user",
                    "snippet": "Awesome video",
                },
                {
                    "link": "https://www.instagram.com/explore/",  # non-post, should be skipped
                    "title": "Explore",
                },
            ]
        }

        class MockResponse:
            status_code = 200
            def json(self):
                return mock_response_data

        class MockClient:
            def __init__(self, *args, **kwargs):
                pass
            def __enter__(self):
                return self
            def __exit__(self, *args):
                pass
            def get(self, url, params=None, **kwargs):
                return MockResponse()

        monkeypatch.setattr(httpx, "Client", MockClient)

        backend = GoogleProgrammableSearchBackend(api_key="fake_key", cx="fake_cx")
        provider = SearchEngineDiscoveryProvider(backend=backend)
        assert provider.is_available()[0] is True

        candidates = provider.search("target_user", limit=5)
        assert len(candidates) == 2
        assert candidates[0].shortcode == "C_GOOGLE_1"
        assert candidates[0].content_type == ContentType.POST
        assert candidates[1].shortcode == "C_GOOGLE_2"
        assert candidates[1].content_type == ContentType.REEL

    def test_bing_backend_rate_limit(self, monkeypatch):
        class Mock429Response:
            status_code = 429
            text = "Too Many Requests"
            def json(self):
                return {}

        class MockClient:
            def __init__(self, *args, **kwargs):
                pass
            def __enter__(self):
                return self
            def __exit__(self, *args):
                pass
            def get(self, url, **kwargs):
                return Mock429Response()

        monkeypatch.setattr(httpx, "Client", MockClient)

        backend = BingWebSearchBackend(api_key="fake_bing_key")
        provider = SearchEngineDiscoveryProvider(backend=backend)
        with pytest.raises(DiscoveryProviderError, match="rate limit exceeded"):
            provider.search("target_user")
