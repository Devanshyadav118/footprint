"""Mock Discovery Provider for offline development and deterministic testing."""
from __future__ import annotations

from typing import Any, List, Optional, Sequence, Tuple

from src.discovery.base import BaseDiscoveryProvider, DiscoveryProviderError
from src.discovery.models import CandidatePost, ContentType, DiscoveryProvenance
from src.discovery.normalizer import normalize_username


class MockDiscoveryProvider(BaseDiscoveryProvider):
    """Predictable discovery provider for tests and offline demonstrations."""

    def __init__(
        self,
        name: str = "mock_provider",
        mock_candidates: Optional[Sequence[dict]] = None,
        should_fail: bool = False,
        failure_message: str = "Simulated mock provider failure",
    ):
        self._name = name
        self._mock_candidates = mock_candidates or [
            {
                "shortcode": "C_TEST_POST_001",
                "content_type": ContentType.POST,
                "post_owner": "influencer_one",
                "title": "Discussion on technology",
            },
            {
                "shortcode": "D_TEST_REEL_002",
                "content_type": ContentType.REEL,
                "post_owner": "creator_two",
                "title": "Cooking tutorial reel",
            },
            {
                "shortcode": "E_TEST_POST_003",
                "content_type": ContentType.POST,
                "post_owner": "brand_official",
                "title": "Product launch announcement",
            },
        ]
        self._should_fail = should_fail
        self._failure_message = failure_message

    @property
    def name(self) -> str:
        return self._name

    @property
    def description(self) -> str:
        return "Generates predictable mock candidate posts for testing."

    def is_available(self) -> Tuple[bool, str]:
        if self._should_fail:
            return False, "Configured to simulate failure"
        return True, "Ready (offline mock)"

    def search(
        self,
        target_username: str,
        limit: Optional[int] = None,
        **kwargs: Any,
    ) -> List[CandidatePost]:
        if self._should_fail:
            raise DiscoveryProviderError(self.name, self._failure_message)

        norm_user = normalize_username(target_username)
        candidates: List[CandidatePost] = []

        for item in self._mock_candidates:
            shortcode = item["shortcode"]
            c_type = item.get("content_type", ContentType.POST)
            tag = "reel" if c_type == ContentType.REEL else "p"
            canonical_url = f"https://www.instagram.com/{tag}/{shortcode}/"

            candidates.append(
                CandidatePost(
                    target_username=norm_user,
                    post_url=canonical_url,
                    original_url=canonical_url,
                    shortcode=shortcode,
                    content_type=c_type,
                    discovery_provider=self.name,
                    discovery_query=f'site:instagram.com "{norm_user}"',
                    post_owner=item.get("post_owner"),
                    metadata={"mock_title": item.get("title")},
                    provenance=[
                        DiscoveryProvenance(
                            provider_name=self.name,
                            query=f'site:instagram.com "{norm_user}"',
                            raw_url=canonical_url,
                        )
                    ],
                )
            )

            if limit is not None and len(candidates) >= limit:
                break

        return candidates
