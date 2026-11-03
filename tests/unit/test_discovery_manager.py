"""Unit tests for Footprint Discovery Manager and multi-provider deduplication."""
import pytest

from src.discovery.base import DiscoveryError
from src.discovery.manager import DiscoveryManager
from src.discovery.models import ContentType
from src.discovery.providers.direct_input import DirectInputProvider
from src.discovery.providers.mock_provider import MockDiscoveryProvider
from src.discovery.providers.retired_bing import RetiredBingProvider
from src.discovery.storage import DiscoveryStorage


class TestDiscoveryManager:
    def test_default_providers_registered(self, tmp_path):
        db_path = tmp_path / "test_disc.sqlite3"
        storage = DiscoveryStorage(db_path=db_path)
        manager = DiscoveryManager(storage=storage, auto_register_defaults=True)

        providers = {p["name"]: p for p in manager.list_providers()}
        assert "direct_input" in providers
        assert "brave" in providers
        assert "serper" in providers
        assert "exa" in providers
        assert "google_custom_search" in providers
        assert "bing" in providers

        # Verify bing is marked retired and unavailable
        assert providers["bing"]["retired"] is True
        assert providers["bing"]["available"] is False

        # Verify google is marked deprecated
        assert providers["google_custom_search"]["deprecated"] is True

    def test_requesting_retired_bing_raises_discovery_error(self, tmp_path):
        db_path = tmp_path / "test_disc.sqlite3"
        storage = DiscoveryStorage(db_path=db_path)
        manager = DiscoveryManager(storage=storage, auto_register_defaults=True)

        with pytest.raises(DiscoveryError, match="permanently retired"):
            manager.discover(target_username="target_user", provider_names=["bing"])

    def test_deduplication_and_provenance_merging(self, tmp_path):
        db_path = tmp_path / "test_disc.sqlite3"
        storage = DiscoveryStorage(db_path=db_path)
        manager = DiscoveryManager(storage=storage, auto_register_defaults=False)

        # Both mock providers will return C_SHARED_123
        p1 = MockDiscoveryProvider(
            name="mock_one",
            mock_candidates=[
                {"shortcode": "C_SHARED_123", "content_type": ContentType.POST, "title": "P1 title"},
                {"shortcode": "C_UNIQUE_P1", "content_type": ContentType.POST},
            ],
        )
        p2 = MockDiscoveryProvider(
            name="mock_two",
            mock_candidates=[
                {"shortcode": "C_SHARED_123", "content_type": ContentType.POST, "title": "P2 title"},
                {"shortcode": "C_UNIQUE_P2", "content_type": ContentType.REEL},
            ],
        )

        manager.register_provider(p1)
        manager.register_provider(p2)

        result = manager.discover(target_username="target_user", persist=True)

        assert result.total_discovered == 4
        assert result.unique_candidates == 3  # C_SHARED_123, C_UNIQUE_P1, C_UNIQUE_P2
        assert result.strategy == "multi_provider"

        shared = next(c for c in result.candidates if c.shortcode == "C_SHARED_123")
        assert len(shared.provenance) == 2
        provider_names = {p.provider_name for p in shared.provenance}
        assert provider_names == {"mock_one", "mock_two"}

        # Verify provider metrics
        assert "mock_one" in result.provider_metrics
        assert "mock_two" in result.provider_metrics
        assert result.provider_metrics["mock_one"].unique_candidate_posts == 2

        # Verify storage also persisted 3 unique candidates
        saved = storage.get_candidates(result.investigation_id)
        assert len(saved) == 3

    def test_provider_failure_isolation(self, tmp_path):
        db_path = tmp_path / "test_disc.sqlite3"
        storage = DiscoveryStorage(db_path=db_path)
        manager = DiscoveryManager(storage=storage, auto_register_defaults=False)

        failing_provider = MockDiscoveryProvider(name="failing_mock", should_fail=True)
        healthy_provider = MockDiscoveryProvider(
            name="healthy_mock",
            mock_candidates=[{"shortcode": "C_HEALTHY_1", "content_type": ContentType.POST}],
        )

        manager.register_provider(failing_provider)
        manager.register_provider(healthy_provider)

        result = manager.discover(target_username="target_user", provider_names=["failing_mock", "healthy_mock"])

        assert result.unique_candidates == 1
        assert result.candidates[0].shortcode == "C_HEALTHY_1"
        assert "healthy_mock" in result.providers_used
        assert "failing_mock" not in result.providers_used
        assert len(result.provider_metrics["failing_mock"].errors) > 0

    def test_requesting_unregistered_provider_raises(self, tmp_path):
        storage = DiscoveryStorage(db_path=tmp_path / "db.sqlite3")
        manager = DiscoveryManager(storage=storage, auto_register_defaults=False)

        with pytest.raises(DiscoveryError, match="not registered"):
            manager.discover(target_username="target_user", provider_names=["nonexistent_provider"])
