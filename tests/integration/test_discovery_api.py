"""Integration tests for Discovery Engine API endpoints."""
import pytest
from starlette.testclient import TestClient

from src.web.app import app


@pytest.fixture
def client():
    # Use TestClient with base_url
    return TestClient(app)


class TestDiscoveryAPI:
    def test_list_providers(self, client):
        resp = client.get("/api/discovery/providers")
        assert resp.status_code == 200
        data = resp.json()
        assert "providers" in data
        names = [p["name"] for p in data["providers"]]
        assert "direct_input" in names
        assert "search_engine" in names

    def test_discovery_search_direct_urls(self, client):
        req_body = {
            "target_username": "@target_investigation_user",
            "urls": [
                "https://www.instagram.com/p/C_API_TEST1/",
                "https://www.instagram.com/reel/C_API_TEST2/?igsh=123",
            ],
            "providers": ["direct_input"],
        }
        resp = client.post("/api/discovery/search", json=req_body)
        assert resp.status_code == 200
        data = resp.json()

        assert data["target_username"] == "target_investigation_user"
        assert data["unique_candidates"] == 2
        inv_id = data["investigation_id"]

        # Fetch investigation
        inv_resp = client.get(f"/api/discovery/{inv_id}")
        assert inv_resp.status_code == 200
        inv_data = inv_resp.json()
        assert inv_data["target_username"] == "target_investigation_user"
        assert inv_data["unique_candidates"] == 2

        # Fetch candidates
        cand_resp = client.get(f"/api/discovery/{inv_id}/candidates")
        assert cand_resp.status_code == 200
        cands = cand_resp.json()
        assert len(cands) == 2
        candidate_id = cands[0]["candidate_id"]

        # Update candidate status
        patch_resp = client.patch(
            f"/api/discovery/candidates/{candidate_id}",
            json={
                "inspection_status": "inspected",
                "post_owner": "creator_handle",
                "metadata": {"test_key": "test_val"},
            },
        )
        assert patch_resp.status_code == 200

        # Check that candidate status was updated
        cand_resp2 = client.get(f"/api/discovery/{inv_id}/candidates?status=inspected")
        assert cand_resp2.status_code == 200
        inspected_cands = cand_resp2.json()
        assert len(inspected_cands) == 1
        assert inspected_cands[0]["candidate_id"] == candidate_id
        assert inspected_cands[0]["post_owner"] == "creator_handle"

    def test_search_rejects_malformed_username(self, client):
        resp = client.post(
            "/api/discovery/search",
            json={"target_username": "invalid..username with spaces!"},
        )
        assert resp.status_code == 400
        assert "Invalid target username" in resp.json()["detail"]

    def test_add_candidates_to_investigation(self, client):
        # First create an investigation via search
        create_resp = client.post(
            "/api/discovery/search",
            json={
                "target_username": "batch_user",
                "urls": ["https://www.instagram.com/p/C_INITIAL_1/"],
                "providers": ["direct_input"],
            },
        )
        assert create_resp.status_code == 200
        inv_id = create_resp.json()["investigation_id"]

        # Add more candidate URLs to the same investigation
        add_resp = client.post(
            f"/api/discovery/{inv_id}/candidates",
            json={
                "urls": [
                    "https://www.instagram.com/reel/C_ADDITIONAL_2/",
                    "https://www.instagram.com/p/C_INITIAL_1/",  # duplicate
                ]
            },
        )
        assert add_resp.status_code == 200
        add_data = add_resp.json()
        assert add_data["submitted"] == 2
        assert add_data["inserted"] == 1  # only C_ADDITIONAL_2 is new
        assert add_data["updated"] == 1   # C_INITIAL_1 updated provenance

        # Verify candidate list has both
        cands_resp = client.get(f"/api/discovery/{inv_id}/candidates")
        assert cands_resp.status_code == 200
        assert len(cands_resp.json()) == 2

    def test_nonexistent_investigation_returns_404(self, client):
        resp = client.get("/api/discovery/nonexistent_investigation_999")
        assert resp.status_code == 404
