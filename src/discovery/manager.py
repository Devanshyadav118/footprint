"""Discovery Manager for orchestrating multi-provider candidate post discovery."""
from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional, Sequence

from src.discovery.base import BaseDiscoveryProvider, DiscoveryError, DiscoveryProviderError
from src.discovery.models import CandidatePost, DiscoveryResult, Investigation
from src.discovery.normalizer import normalize_username
from src.discovery.providers.direct_input import DirectInputProvider
from src.discovery.providers.search_engine import SearchEngineDiscoveryProvider
from src.discovery.storage import DiscoveryStorage

logger = logging.getLogger(__name__)


class DiscoveryManager:
    """Manages discovery providers, deduplicates candidates, and coordinates persistence."""

    def __init__(
        self,
        storage: Optional[DiscoveryStorage] = None,
        auto_register_defaults: bool = True,
    ):
        self._providers: Dict[str, BaseDiscoveryProvider] = {}
        self.storage = storage or DiscoveryStorage()

        if auto_register_defaults:
            self.register_provider(DirectInputProvider())
            self.register_provider(SearchEngineDiscoveryProvider())

    def register_provider(self, provider: BaseDiscoveryProvider) -> None:
        """Registers a discovery provider instance."""
        if not isinstance(provider, BaseDiscoveryProvider):
            raise TypeError(f"Provider must implement BaseDiscoveryProvider, got {type(provider)}")
        self._providers[provider.name] = provider
        logger.info("Registered discovery provider: %s", provider.name)

    def get_provider(self, name: str) -> Optional[BaseDiscoveryProvider]:
        return self._providers.get(name)

    def list_providers(self) -> List[Dict[str, Any]]:
        """Returns metadata and readiness status for all registered providers."""
        results = []
        for name, provider in self._providers.items():
            ready, reason = provider.is_available()
            results.append({
                "name": name,
                "description": provider.description,
                "available": ready,
                "reason": reason,
            })
        return results

    def discover(
        self,
        target_username: str,
        provider_names: Optional[Sequence[str]] = None,
        limit_per_provider: Optional[int] = 10,
        investigation_id: Optional[str] = None,
        persist: bool = True,
        urls: Optional[Sequence[str]] = None,
        **kwargs: Any,
    ) -> DiscoveryResult:
        """Executes discovery across selected providers, deduplicating findings.

        Args:
            target_username: Target Instagram username or profile URL.
            provider_names: Subset of provider names to run. If None, runs all available providers.
            limit_per_provider: Limit of candidates fetched per provider.
            investigation_id: Existing investigation ID, or None to create a new one.
            persist: Whether to persist results to SQLite storage.
            urls: Optional list of URLs for direct input provider.
            **kwargs: Extra parameters passed to providers.

        Returns:
            DiscoveryResult containing merged unique candidates and discovery metadata.
        """
        clean_user = normalize_username(target_username)

        # Select providers
        if provider_names:
            providers_to_run = []
            for name in provider_names:
                p = self.get_provider(name)
                if not p:
                    raise DiscoveryError(f"Requested provider '{name}' is not registered.")
                providers_to_run.append(p)
        else:
            # Run all registered providers that are available
            providers_to_run = [p for p in self._providers.values() if p.is_available()[0]]

        if not providers_to_run:
            logger.warning("No available discovery providers found to run for target %s", clean_user)

        # Create or verify investigation
        if persist:
            if investigation_id:
                inv = self.storage.get_investigation(investigation_id)
                if not inv:
                    inv = self.storage.create_investigation(target_username=clean_user, investigation_id=investigation_id)
            else:
                inv = self.storage.create_investigation(target_username=clean_user)
            active_inv_id = inv.investigation_id
        else:
            active_inv_id = investigation_id or "ephemeral"

        all_discovered_count = 0
        deduped: Dict[str, CandidatePost] = {}
        successful_providers: List[str] = []

        for provider in providers_to_run:
            provider_kwargs = dict(kwargs)
            if provider.name == "direct_input" and urls is not None:
                provider_kwargs["urls"] = urls

            try:
                candidates = provider.search(
                    target_username=clean_user,
                    limit=limit_per_provider,
                    **provider_kwargs,
                )
                successful_providers.append(provider.name)
            except DiscoveryProviderError as e:
                logger.error("Discovery provider '%s' failed: %s", provider.name, e)
                continue
            except Exception as e:
                logger.error("Unexpected error in discovery provider '%s': %s", provider.name, e, exc_info=True)
                continue

            all_discovered_count += len(candidates)

            # Deduplicate by shortcode
            for cand in candidates:
                cand.investigation_id = active_inv_id
                if cand.shortcode in deduped:
                    # Post was discovered by multiple providers: merge provenance
                    existing = deduped[cand.shortcode]
                    for prov in cand.provenance:
                        existing.add_provenance(prov.provider_name, prov.query, prov.raw_url)
                    existing.metadata.update(cand.metadata)
                else:
                    deduped[cand.shortcode] = cand

        final_candidates = list(deduped.values())

        if persist:
            self.storage.save_candidates(active_inv_id, final_candidates)

        return DiscoveryResult(
            investigation_id=active_inv_id,
            target_username=clean_user,
            total_discovered=all_discovered_count,
            unique_candidates=len(final_candidates),
            providers_used=successful_providers,
            candidates=final_candidates,
        )
