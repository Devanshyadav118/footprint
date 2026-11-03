"""Unit tests for Discovery SQLite persistence."""
import pytest

from src.discovery.models import (
    CandidatePost,
    ContentType,
    DiscoveryProvenance,
    DiscoveryStatus,
    InspectionStatus,
)
from src.discovery.storage import DiscoveryStorage


class TestDiscoveryStorage:
    def test_investigation_lifecycle(self, tmp_path):
        db_path = tmp_path / "test.sqlite3"
        storage = DiscoveryStorage(db_path=db_path)

        inv = storage.create_investigation("alice_wonderland")
        assert inv.target_username == "alice_wonderland"
        assert inv.total_candidates == 0
        assert inv.unique_candidates == 0

        fetched = storage.get_investigation(inv.investigation_id)
        assert fetched is not None
        assert fetched.target_username == "alice_wonderland"

        inv_list = storage.list_investigations()
        assert len(inv_list) == 1
        assert inv_list[0].investigation_id == inv.investigation_id
        storage.close()

    def test_save_and_retrieve_candidates(self, tmp_path):
        db_path = tmp_path / "test.sqlite3"
        storage = DiscoveryStorage(db_path=db_path)
        inv = storage.create_investigation("bob_builder")

        candidates = [
            CandidatePost(
                target_username="bob_builder",
                post_url="https://www.instagram.com/p/C_TEST_1/",
                original_url="https://www.instagram.com/p/C_TEST_1/",
                shortcode="C_TEST_1",
                content_type=ContentType.POST,
                discovery_provider="direct_input",
                provenance=[DiscoveryProvenance(provider_name="direct_input", raw_url="url1")],
            ),
            CandidatePost(
                target_username="bob_builder",
                post_url="https://www.instagram.com/reel/C_TEST_2/",
                original_url="https://www.instagram.com/reel/C_TEST_2/",
                shortcode="C_TEST_2",
                content_type=ContentType.REEL,
                discovery_provider="direct_input",
                provenance=[DiscoveryProvenance(provider_name="direct_input", raw_url="url2")],
            ),
        ]

        inserted, updated = storage.save_candidates(inv.investigation_id, candidates)
        assert inserted == 2
        assert updated == 0

        fetched = storage.get_candidates(inv.investigation_id)
        assert len(fetched) == 2
        assert fetched[0].shortcode == "C_TEST_1"
        assert fetched[1].shortcode == "C_TEST_2"

        # Update candidate status
        updated_ok = storage.update_candidate_inspection_status(
            candidate_id=fetched[0].candidate_id,
            inspection_status=InspectionStatus.INSPECTED,
            post_owner="brand_account",
            metadata_updates={"comment_count": 42},
        )
        assert updated_ok is True

        c1 = storage.get_candidate_by_id(fetched[0].candidate_id)
        assert c1.inspection_status == InspectionStatus.INSPECTED
        assert c1.post_owner == "brand_account"
        assert c1.metadata.get("comment_count") == 42

        # Filter by status
        pending = storage.get_candidates(inv.investigation_id, status=InspectionStatus.PENDING)
        assert len(pending) == 1
        assert pending[0].shortcode == "C_TEST_2"

        inspected = storage.get_candidates(inv.investigation_id, status=InspectionStatus.INSPECTED)
        assert len(inspected) == 1
        assert inspected[0].shortcode == "C_TEST_1"

        storage.close()

    def test_duplicate_save_merges_provenance(self, tmp_path):
        db_path = tmp_path / "test.sqlite3"
        storage = DiscoveryStorage(db_path=db_path)
        inv = storage.create_investigation("charlie_brown")

        c1 = CandidatePost(
            target_username="charlie_brown",
            post_url="https://www.instagram.com/p/C_SAME_CODE/",
            original_url="url1",
            shortcode="C_SAME_CODE",
            content_type=ContentType.POST,
            discovery_provider="provider_one",
            provenance=[DiscoveryProvenance(provider_name="provider_one", raw_url="url1")],
        )

        inserted1, updated1 = storage.save_candidates(inv.investigation_id, [c1])
        assert inserted1 == 1
        assert updated1 == 0

        # Save again with different provider provenance
        c2 = CandidatePost(
            target_username="charlie_brown",
            post_url="https://www.instagram.com/p/C_SAME_CODE/",
            original_url="url2",
            shortcode="C_SAME_CODE",
            content_type=ContentType.POST,
            discovery_provider="provider_two",
            provenance=[DiscoveryProvenance(provider_name="provider_two", raw_url="url2")],
        )

        inserted2, updated2 = storage.save_candidates(inv.investigation_id, [c2])
        assert inserted2 == 0
        assert updated2 == 1

        all_cands = storage.get_candidates(inv.investigation_id)
        assert len(all_cands) == 1
        assert len(all_cands[0].provenance) == 2
        storage.close()
