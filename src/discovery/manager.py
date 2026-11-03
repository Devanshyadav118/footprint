"""Discovery Manager for orchestrating multi-provider candidate post discovery."""
from __future__ import annotations

import logging
import time
from typing import Any, Dict, List, Optional, Sequence

from src.discovery.base import BaseDiscoveryProvider, DiscoveryError, DiscoveryProviderError
from src.discovery.models import CandidatePost, DiscoveryResult, Investigation, ProviderMetrics
from src.discovery.normalizer import normalize_username
from src.discovery.providers.brave_search import BraveSearchProvider
from src.discovery.providers.direct_input import DirectInputProvider
from src.discovery.providers.exa_search import ExaSearchProvider
from src.discovery.providers.google_custom_search import GoogleCustomSearchProvider
from src.discovery.providers.retired_bing import RetiredBingProvider
from src.discovery.providers.search_engine import SearchEngineDiscoveryProvider
from src.discovery.providers.serper import SerperSearchProvider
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
            # Modern active providers
            self.register_provider(DirectInputProvider())
            self.register_provider(BraveSearchProvider())
            self.register_provider(SerperSearchProvider())
            self.register_provider(ExaSearchProvider())

            # Deprecated and retired providers (registered for clear status reporting and isolation)
            self.register_provider(GoogleCustomSearchProvider())
            self.register_provider(RetiredBingProvider())

            # Backwards-compatible generic facade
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
        """Returns metadata, readiness status, deprecation, and retirement status for all registered providers."""
        results = []
        for name, provider in self._providers.items():
            ready, reason = provider.is_available()
            results.append({
                "name": name,
                "description": provider.description,
                "available": ready,
                "deprecated": getattr(provider, "is_deprecated", False),
                "retired": getattr(provider, "is_retired", False),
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
        """Executes candidate discovery across selected providers, deduplicating findings.

        Strategies:
        - Strategy A (single_provider): Specific non-direct provider selected.
        - Strategy B (multi_provider): Multiple search providers executed concurrently/sequentially.
        - Strategy C (direct_input): Direct candidate URL ingestion without search APIs.

        Args:
            target_username: Target Instagram username or profile URL.
            provider_names: Explicit provider names to run.
            limit_per_provider: Limit of candidates fetched per provider.
            investigation_id: Existing investigation ID, or None to create a new one.
            persist: Whether to persist results to SQLite storage.
            urls: Optional list of URLs for direct input provider.
            **kwargs: Extra parameters passed to providers.

        Returns:
            DiscoveryResult containing merged unique candidates and discovery metadata.
        """
        clean_user = normalize_username(target_username)

        # Determine strategy and providers to run
        if provider_names:
            providers_to_run = []
            for name in provider_names:
                p = self.get_provider(name)
                if not p:
                    raise DiscoveryError(f"Requested provider '{name}' is not registered.")
                if getattr(p, "is_retired", False):
                    raise DiscoveryError(
                        f"Provider '{name}' is permanently retired and unavailable "
                        f"({p.is_available()[1]})."
                    )
                providers_to_run.append(p)

            if len(providers_to_run) == 1:
                strategy = "direct_input" if providers_to_run[0].name == "direct_input" else "single_provider"
            else:
                strategy = "multi_provider"
        else:
            # Default auto-selection:
            # Run all operational, non-retired, non-deprecated providers that are available.
            operational = [
                p for p in self._providers.values()
                if p.is_available()[0]
                and not getattr(p, "is_retired", False)
                and not getattr(p, "is_deprecated", False)
                and p.name != "search_engine"  # exclude redundant facade in auto-run
            ]

            # If user provided URLs, ensure direct_input is included
            if urls:
                direct = self.get_provider("direct_input")
                if direct and direct not in operational:
                    operational.append(direct)

            # If no operational modern search provider is configured and no URLs, check if deprecated Google is configured
            if not operational:
                google = self.get_provider("google_custom_search")
                if google and google.is_available()[0]:
                    operational.append(google)

            providers_to_run = operational
            if urls and len(providers_to_run) == 1 and providers_to_run[0].name == "direct_input":
                strategy = "direct_input"
            elif len(providers_to_run) > 1:
                strategy = "multi_provider"
            else:
                strategy = "single_provider" if providers_to_run else "no_provider_available"

        if not providers_to_run:
            logger.warning("No operational discovery providers available to run for target %s", clean_user)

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
        provider_metrics: Dict[str, ProviderMetrics] = {}

        for provider in providers_to_run:
            provider_kwargs = dict(kwargs)
            if provider.name == "direct_input" and urls is not None:
                provider_kwargs["urls"] = urls

            start_t = time.perf_counter()
            p_metrics = ProviderMetrics(provider_name=provider.name)

            try:
                candidates = provider.search(
                    target_username=clean_user,
                    limit=limit_per_provider,
                    **provider_kwargs,
                )
                successful_providers.append(provider.name)

                # Attach detailed provider metrics if collected by provider
                if hasattr(provider, "last_metrics") and provider.last_metrics is not None:
                    p_metrics = provider.last_metrics
                else:
                    p_metrics.queries_executed = 1
                    p_metrics.raw_results_returned = len(candidates)
                    p_metrics.valid_instagram_urls = len(candidates)
                    p_metrics.unique_candidate_posts = len(candidates)
                    p_metrics.latency_ms = round((time.perf_counter() - start_t) * 1000, 2)

            except DiscoveryProviderError as e:
                logger.error("Discovery provider '%s' failed: %s", provider.name, e)
                p_metrics.errors.append(str(e))
                if "rate limit" in str(e).lower():
                    p_metrics.rate_limited = True
                p_metrics.latency_ms = round((time.perf_counter() - start_t) * 1000, 2)
                provider_metrics[provider.name] = p_metrics
                continue
            except Exception as e:
                logger.error("Unexpected error in discovery provider '%s': %s", provider.name, e, exc_info=True)
                p_metrics.errors.append(f"Unexpected error: {e}")
                p_metrics.latency_ms = round((time.perf_counter() - start_t) * 1000, 2)
                provider_metrics[provider.name] = p_metrics
                continue

            provider_metrics[provider.name] = p_metrics
            all_discovered_count += len(candidates)

            # Deduplicate by shortcode across providers
            for cand in candidates:
                cand.investigation_id = active_inv_id
                if cand.shortcode in deduped:
                    # Post was discovered by multiple providers: merge provenance
                    existing = deduped[cand.shortcode]
                    for prov in cand.provenance:
                        existing.add_provenance(prov.provider_name, prov.query, prov.raw_url)
                    existing.metadata.update(cand.metadata)
                    p_metrics.duplicate_results += 1
                else:
                    deduped[cand.shortcode] = cand

        final_candidates = list(deduped.values())

        if persist:
            self.storage.save_candidates(active_inv_id, final_candidates)

        return DiscoveryResult(
            investigation_id=active_inv_id,
            target_username=clean_user,
            strategy=strategy,
            total_discovered=all_discovered_count,
            unique_candidates=len(final_candidates),
            providers_used=successful_providers,
            candidates=final_candidates,
            provider_metrics=provider_metrics,
        )
