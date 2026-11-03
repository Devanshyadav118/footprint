"""Direct Input Discovery Provider.

Accepts manually supplied candidate Instagram post and Reel URLs, validating,
normalizing, and extracting their shortcodes.
"""
from __future__ import annotations

import logging
from typing import Any, List, Optional, Sequence, Tuple

from src.discovery.base import BaseDiscoveryProvider
from src.discovery.models import CandidatePost, ContentType, DiscoveryProvenance
from src.discovery.normalizer import (
    InvalidInstagramUrlError,
    normalize_instagram_url,
    normalize_username,
)

logger = logging.getLogger(__name__)


class DirectInputProvider(BaseDiscoveryProvider):
    """Discovery provider for investigator-provided Instagram URLs."""

    @property
    def name(self) -> str:
        return "direct_input"

    @property
    def description(self) -> str:
        return "Accepts manually supplied Instagram post and Reel URLs."

    def is_available(self) -> Tuple[bool, str]:
        return True, "Ready (no external API credentials required)"

    def search(
        self,
        target_username: str,
        limit: Optional[int] = None,
        urls: Optional[Sequence[str]] = None,
        **kwargs: Any,
    ) -> List[CandidatePost]:
        """Processes candidate URLs for target_username.

        Args:
            target_username: Target Instagram username.
            limit: Maximum candidate URLs to return.
            urls: Sequence of Instagram post/reel URLs or shortcodes.
            **kwargs: Additional parameters (urls can also be passed as kwargs['urls']).

        Returns:
            List of normalized CandidatePost instances.
        """
        norm_user = normalize_username(target_username)
        raw_urls = urls or kwargs.get("urls") or []

        if isinstance(raw_urls, str):
            raw_urls = [raw_urls]

        candidates: List[CandidatePost] = []
        seen_shortcodes = set()

        for raw_url in raw_urls:
            if not raw_url or not str(raw_url).strip():
                continue

            raw_str = str(raw_url).strip()
            try:
                canonical_url, shortcode, content_type = normalize_instagram_url(raw_str)
            except InvalidInstagramUrlError as e:
                logger.warning("Skipping invalid candidate URL %r: %s", raw_str, e)
                continue

            if shortcode in seen_shortcodes:
                continue
            seen_shortcodes.add(shortcode)

            candidate = CandidatePost(
                target_username=norm_user,
                post_url=canonical_url,
                original_url=raw_str,
                shortcode=shortcode,
                content_type=content_type,
                discovery_provider=self.name,
                discovery_query="direct_input",
                provenance=[
                    DiscoveryProvenance(
                        provider_name=self.name,
                        query="direct_input",
                        raw_url=raw_str,
                    )
                ],
            )
            candidates.append(candidate)

            if limit is not None and len(candidates) >= limit:
                break

        return candidates
