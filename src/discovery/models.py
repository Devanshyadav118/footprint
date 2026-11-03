"""Data models for Footprint Discovery Engine."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class ContentType(str, Enum):
    POST = "post"
    REEL = "reel"
    TV = "tv"
    UNKNOWN = "unknown"


class DiscoveryStatus(str, Enum):
    DISCOVERED = "discovered"
    DUPLICATE = "duplicate"


class InspectionStatus(str, Enum):
    PENDING = "pending"
    INSPECTED = "inspected"
    VERIFIED = "verified"
    UNAVAILABLE = "unavailable"
    FAILED = "failed"


class DiscoveryProvenance(BaseModel):
    """Tracks which provider discovered a candidate, query used, and timestamp."""
    provider_name: str
    query: Optional[str] = None
    discovered_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    raw_url: str


class CandidatePost(BaseModel):
    """Represents a discovered public post/reel that may contain target interactions."""
    candidate_id: str = Field(default_factory=lambda: uuid.uuid4().hex)
    investigation_id: Optional[str] = None
    target_username: str
    post_url: str  # Canonical Instagram URL
    original_url: str  # Raw URL as input/found
    shortcode: str
    content_type: ContentType = ContentType.POST
    discovery_provider: str
    discovery_query: Optional[str] = None
    discovery_timestamp: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    post_owner: Optional[str] = None
    discovery_status: DiscoveryStatus = DiscoveryStatus.DISCOVERED
    inspection_status: InspectionStatus = InspectionStatus.PENDING
    provenance: List[DiscoveryProvenance] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)

    def add_provenance(self, provider_name: str, query: Optional[str], raw_url: str) -> None:
        """Record an additional provider that discovered this same candidate."""
        self.provenance.append(
            DiscoveryProvenance(
                provider_name=provider_name,
                query=query,
                discovered_at=datetime.now(timezone.utc).isoformat(),
                raw_url=raw_url,
            )
        )


class ProviderMetrics(BaseModel):
    """Quality and performance metrics for a discovery provider execution."""
    provider_name: str
    queries_executed: int = 0
    raw_results_returned: int = 0
    valid_instagram_urls: int = 0
    unique_candidate_posts: int = 0
    duplicate_results: int = 0
    invalid_urls: int = 0
    errors: List[str] = Field(default_factory=list)
    rate_limited: bool = False
    latency_ms: float = 0.0


class Investigation(BaseModel):
    """Represents a reverse comment search investigation."""
    investigation_id: str = Field(default_factory=lambda: uuid.uuid4().hex)
    target_username: str
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    total_candidates: int = 0
    unique_candidates: int = 0
    status: str = "active"


class DiscoveryResult(BaseModel):
    """Result returned by the Discovery Manager after querying providers."""
    investigation_id: str
    target_username: str
    strategy: str = "multi_provider"
    total_discovered: int
    unique_candidates: int
    providers_used: List[str]
    candidates: List[CandidatePost]
    provider_metrics: Dict[str, ProviderMetrics] = Field(default_factory=dict)
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
