"""FastAPI endpoints for Footprint Discovery Engine."""
from __future__ import annotations

from typing import Any, Dict, List, Optional
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from src.discovery.base import DiscoveryError
from src.discovery.manager import DiscoveryManager
from src.discovery.models import (
    CandidatePost,
    DiscoveryResult,
    InspectionStatus,
    Investigation,
)
from src.discovery.normalizer import InvalidInstagramUrlError, InvalidUsernameError
from src.discovery.storage import DiscoveryStorage

router = APIRouter(prefix="/api/discovery", tags=["discovery"])

# Global shared manager instance for the web process
_storage = DiscoveryStorage()
_manager = DiscoveryManager(storage=_storage)


def get_discovery_manager() -> DiscoveryManager:
    return _manager


class DiscoverySearchRequest(BaseModel):
    target_username: str = Field(..., description="Target Instagram username, handle, or profile URL")
    providers: Optional[List[str]] = Field(None, description="List of provider names to run (runs all available if omitted)")
    limit_per_provider: Optional[int] = Field(10, ge=1, le=50, description="Max candidate results per provider")
    urls: Optional[List[str]] = Field(None, description="Direct Instagram URLs for direct_input provider")
    investigation_id: Optional[str] = Field(None, description="Optional existing investigation ID to append to")


class AddCandidatesRequest(BaseModel):
    urls: List[str] = Field(..., description="List of Instagram post/reel URLs or shortcodes")


class UpdateCandidateStatusRequest(BaseModel):
    inspection_status: InspectionStatus
    post_owner: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


@router.get("/providers")
def list_providers():
    """Lists registered discovery providers and their availability status."""
    return {"providers": _manager.list_providers()}


@router.get("/investigations", response_model=List[Investigation])
def list_investigations(limit: int = Query(50, ge=1, le=200)):
    """Lists recent discovery investigations."""
    return _storage.list_investigations(limit=limit)


@router.post("/search", response_model=DiscoveryResult)
def run_discovery_search(req: DiscoverySearchRequest):
    """Executes candidate post discovery for an Instagram target username."""
    try:
        result = _manager.discover(
            target_username=req.target_username,
            provider_names=req.providers,
            limit_per_provider=req.limit_per_provider,
            investigation_id=req.investigation_id,
            urls=req.urls,
            persist=True,
        )
        return result
    except InvalidUsernameError as e:
        raise HTTPException(status_code=400, detail=f"Invalid target username: {e}") from e
    except DiscoveryError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Discovery search failed: {e}") from e


@router.get("/{investigation_id}", response_model=Investigation)
def get_investigation(investigation_id: str):
    """Retrieves metadata and statistics for a specific investigation."""
    inv = _storage.get_investigation(investigation_id)
    if not inv:
        raise HTTPException(status_code=404, detail=f"Investigation '{investigation_id}' not found.")
    return inv


@router.get("/{investigation_id}/candidates", response_model=List[CandidatePost])
def get_investigation_candidates(
    investigation_id: str,
    status: Optional[InspectionStatus] = None,
    limit: Optional[int] = Query(None, ge=1, le=500),
):
    """Retrieves discovered candidate posts for an investigation."""
    inv = _storage.get_investigation(investigation_id)
    if not inv:
        raise HTTPException(status_code=404, detail=f"Investigation '{investigation_id}' not found.")
    return _storage.get_candidates(investigation_id, status=status, limit=limit)


@router.post("/{investigation_id}/candidates")
def add_candidates_to_investigation(
    investigation_id: str,
    req: AddCandidatesRequest,
):
    """Manually adds candidate Instagram URLs to an existing investigation."""
    inv = _storage.get_investigation(investigation_id)
    if not inv:
        raise HTTPException(status_code=404, detail=f"Investigation '{investigation_id}' not found.")

    direct_provider = _manager.get_provider("direct_input")
    if not direct_provider:
        raise HTTPException(status_code=500, detail="Direct input provider is not registered.")

    candidates = direct_provider.search(
        target_username=inv.target_username,
        urls=req.urls,
    )

    inserted, updated = _storage.save_candidates(investigation_id, candidates)
    return {
        "investigation_id": investigation_id,
        "submitted": len(req.urls),
        "valid_candidates": len(candidates),
        "inserted": inserted,
        "updated": updated,
    }


@router.patch("/candidates/{candidate_id}")
def update_candidate(
    candidate_id: str,
    req: UpdateCandidateStatusRequest,
):
    """Updates inspection status or metadata of a candidate post."""
    updated = _storage.update_candidate_inspection_status(
        candidate_id=candidate_id,
        inspection_status=req.inspection_status,
        post_owner=req.post_owner,
        metadata_updates=req.metadata,
    )
    if not updated:
        raise HTTPException(status_code=404, detail=f"Candidate '{candidate_id}' not found.")
    return {"updated": True, "candidate_id": candidate_id}
