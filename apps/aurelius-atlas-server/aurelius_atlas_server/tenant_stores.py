"""Tenant stores: each tenant's own indices and type registry, and the request's store set (TSS-01 to TSS-08).

With tenancy off, or for the operator organization, the store set is the default one, the indices of a
single-tenant deployment (TSS-01, TSS-02). Another tenant's indices carry its alias in their prefix (TSS-03,
DD-568). The provisioned tenants' store sets are opened at start, as the default is (TSS-04), and a tenant
provisioned later on its first request (TPR-08). The routes read their stores through ``stores(request)`` (TSS-06,
DD-570).
"""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable, Iterator, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING

from aurelius_atlas_core.atlas_audit_service import AtlasAuditService
from aurelius_atlas_core.documents_es import ElasticsearchEntityDocuments
from aurelius_atlas_core.entity_audit_listener import EntityAuditListener
from aurelius_atlas_core.entity_audit_repository import ElasticsearchEntityAuditRepository
from aurelius_atlas_core.entity_change_notifier import EntityChangeNotifier
from aurelius_atlas_core.entity_store import EntityStore
from aurelius_atlas_core.index_setup import GOV_QUALITY, INDEX_PREFIX, LinkedKind
from aurelius_atlas_core.model_loader import ModelLoader
from aurelius_atlas_core.search_ranking import SEARCH_RANKING_SUFFIX, SearchRankingStore
from aurelius_atlas_core.task_management import TaskManagement
from aurelius_atlas_core.type_alias_store import TYPE_ALIASES_SUFFIX, TypeAliasStore
from aurelius_atlas_core.typedef_audit_listener import BufferedTypeDefAuditListener
from aurelius_atlas_core.typedef_document import ElasticsearchTypedefDocument
from aurelius_atlas_core.typedef_store import TypedefStore
from aurelius_atlas_model.errors import AtlasError, AtlasErrorCode
from aurelius_atlas_store_es import ElasticsearchStore, StoreError
from aurelius_atlas_typesystem.registry import TypeRegistry
from fastapi import Request

from aurelius_atlas_server.tenancy import Tenancy

if TYPE_CHECKING:
    from aurelius_atlas_server.events import EventBus

__all__ = [
    "STORE_SUFFIXES",
    "TENANT_SEGMENT",
    "TenantStoreSets",
    "TenantStores",
    "index_prefix",
    "load_models",
    "open_request_stores",
    "open_stores",
    "store_aliases",
    "stores",
    "tenant_prefix",
]

TENANT_SEGMENT = "tenant"
"""What sets a tenant's indices apart from the default ones: ``aurelius-atlas-tenant-<alias>-*`` (DD-565, DD-568)."""

STORE_SUFFIXES = (
    "entities",
    "unique-values",
    "entity-journal",
    *(kind.value for kind in LinkedKind),
    GOV_QUALITY,
    "entity-audits",
    "typedefs",
    TYPE_ALIASES_SUFFIX,
    SEARCH_RANKING_SUFFIX,
)
"""The alias of each index a store set opens, after its prefix; removal deletes what is behind them (DD-574)."""

type Opener = Callable[[str], Awaitable["TenantStores"]]
"""Opens the store set of an index prefix."""

type Hook = Callable[["TenantStores"], Awaitable[None]]
"""Called with a store set as it opens, or before it closes: its workers start or stop (WPT-02)."""


@dataclass(frozen=True)
class TenantStores:
    """One tenant's catalogue: its type registry and the stores over its indices (TSS-03, TSS-05)."""

    prefix: str
    registry: TypeRegistry
    documents: ElasticsearchEntityDocuments
    entity_store: EntityStore
    entity_audits: ElasticsearchEntityAuditRepository
    typedef_store: TypedefStore
    type_aliases: TypeAliasStore
    search_ranking: SearchRankingStore
    """The tenant's ranking factors for a hybrid search (RNK-01)."""
    task_management: TaskManagement
    admin_audits: AtlasAuditService
    notifier: EntityChangeNotifier
    events: EventBus | None = None
    import_export_lock: asyncio.Lock = field(default_factory=asyncio.Lock, compare=False)
    """One export or import at a time in this store set (EXP-01, WPT-06, DD-578)."""


def index_prefix(tenant: str | None, tenancy: Tenancy | None) -> str:
    """The prefix of a tenant's indices: the default for no tenant or the operator organization, else the tenant's
    (TSS-01 to TSS-03).
    """  # noqa: D205 - one sentence
    if tenant is None or tenancy is None or tenant == tenancy.operator_organization:
        return INDEX_PREFIX
    return tenant_prefix(tenant)


def tenant_prefix(alias: str) -> str:
    """The prefix of the indices of a tenant other than the operator organization (TSS-03, DD-568)."""
    return f"{INDEX_PREFIX}-{TENANT_SEGMENT}-{alias}"


async def open_stores(  # noqa: PLR0913 - the store set's existing configuration and its event bus
    store: ElasticsearchStore,
    prefix: str,
    *,
    models_dirs: Sequence[Path],
    embedding_dimensions: int | None,
    typedef_refresh_seconds: float,
    events: EventBus | None = None,
) -> TenantStores:
    """Open the store set of the prefix on the open store: its indices created when missing, its registry loaded
    from its type definitions, the models loaded, interrupted writes recovered (TSS-04, ENS-01, ENS-07, TDS-12,
    MDL-16).
    """  # noqa: D205 - one sentence
    client = store.client
    registry = TypeRegistry()
    documents = ElasticsearchEntityDocuments(client, prefix, embedding_dimensions=embedding_dimensions)
    entity_store = EntityStore(registry, documents)
    await entity_store.prepare()
    entity_audits = ElasticsearchEntityAuditRepository(client, prefix)
    await entity_audits.prepare()
    typedef_store = TypedefStore(
        registry,
        ElasticsearchTypedefDocument(client, f"{prefix}-typedefs"),
        usage=entity_store.type_in_use,
        left_out=entity_store.classification_left_out,
        refresh_seconds=typedef_refresh_seconds,
    )
    await typedef_store.load()
    type_aliases = TypeAliasStore(client, f"{prefix}-{TYPE_ALIASES_SUFFIX}", registry)
    await type_aliases.prepare()
    search_ranking = SearchRankingStore(client, f"{prefix}-{SEARCH_RANKING_SUFFIX}")
    await search_ranking.prepare()
    admin_audits = AtlasAuditService(entity_store)
    await load_models(typedef_store, admin_audits, models_dirs)
    await entity_store.recover()
    notifier = EntityChangeNotifier(entity_store, [EntityAuditListener(entity_audits, entity_store.now)])
    return TenantStores(
        prefix=prefix,
        registry=registry,
        documents=documents,
        entity_store=entity_store,
        entity_audits=entity_audits,
        typedef_store=typedef_store,
        type_aliases=type_aliases,
        search_ranking=search_ranking,
        task_management=TaskManagement(entity_store, notifier=notifier, audits=entity_audits),
        admin_audits=admin_audits,
        notifier=notifier,
        events=events,
    )


def store_aliases(prefix: str) -> list[str]:
    """The alias of each index of the prefix's store set (TPR-05, DD-574)."""
    return [f"{prefix}-{suffix}" for suffix in STORE_SUFFIXES]


class TenantStoreSets(Mapping[str, TenantStores]):
    """The open store sets by index prefix: the default always, a tenant's opened on demand (TPR-08).

    ``opener`` opens a store set that provisioning made, without loading the models again. ``opened`` is called
    with each store set as it opens, ``closing`` before it closes (WPT-02).
    """

    def __init__(self, opener: Opener, *, opened: Hook | None = None, closing: Hook | None = None) -> None:
        self._opened: dict[str, TenantStores] = {}
        self._opener = opener
        self._on_opened = opened
        self._on_closing = closing
        self._lock = asyncio.Lock()
        self._opening_locks: dict[str, asyncio.Lock] = {}
        self._retained: frozenset[str] | None = None

    def __getitem__(self, prefix: str) -> TenantStores:
        return self._opened[prefix]

    def __iter__(self) -> Iterator[str]:
        return iter(self._opened)

    def __len__(self) -> int:
        return len(self._opened)

    async def add(self, stores: TenantStores) -> None:
        """Keep a store set opened elsewhere, the start's, as open (WPT-02)."""
        async with self._lock:
            await self._keep(stores)

    async def ensure(self, prefix: str) -> TenantStores:
        """The store set of the prefix, opened first when it isn't open; openings of different tenants run in
        parallel, each holding only its own lock (TPR-08).
        """  # noqa: D205 - one sentence
        stores = self._opened.get(prefix)
        if stores is not None:
            return stores
        async with self._opening(prefix):
            stores = self._opened.get(prefix)
            if stores is None:
                opened = await self._opener(prefix)
                async with self._lock:
                    # retain or close may have run while the opener was open: only keep a set that is still wanted.
                    if prefix == INDEX_PREFIX or self._retained is None or prefix in self._retained:
                        await self._keep(opened)
                        stores = self._opened.get(prefix)
                if stores is None:
                    if self._on_closing is not None:
                        await self._on_closing(opened)
                    msg = f"The store set of {prefix} was closed while it opened"
                    raise StoreError(msg)
            return stores

    def _opening(self, prefix: str) -> asyncio.Lock:
        """The lock of one prefix's opening, made once and kept: a task may hold it while another reads the dict.

        Reading and inserting without an await is atomic on the event loop, so the global lock is not needed here.
        """
        lock = self._opening_locks.get(prefix)
        if lock is None:
            lock = self._opening_locks[prefix] = asyncio.Lock()
        return lock

    async def retain(self, prefixes: frozenset[str]) -> None:
        """Close every tenant's store set whose prefix isn't among ``prefixes``, its workers stopped first; never
        the default's. A retain of the same prefixes as the last one is a no-op (TPR-08, WPT-02).
        """  # noqa: D205 - one sentence
        if prefixes == self._retained:
            return
        async with self._lock:
            for prefix in [prefix for prefix in self._opened if prefix != INDEX_PREFIX and prefix not in prefixes]:
                await self._drop(prefix)
            self._retained = prefixes

    async def follow(self, tenancy: Tenancy) -> None:
        """Open the store set of every provisioned tenant and close the others' (TPR-08, WPT-04)."""
        prefixes = frozenset(index_prefix(tenant, tenancy) for tenant in tenancy.tenants)
        await self.retain(prefixes)
        for prefix in sorted(prefixes):
            await self.ensure(prefix)

    async def close(self) -> None:
        """Close every store set, the default's too: the server stops (WPT-02)."""
        async with self._lock:
            snapshot = list(self._opened)  # the loop drops from _opened, so it reads a copy
            for prefix in snapshot:
                await self._drop(prefix)
            self._retained = None  # a fresh process opens every store set again, nothing is remembered

    async def _keep(self, stores: TenantStores) -> None:
        self._opened[stores.prefix] = stores
        if self._on_opened is not None:
            await self._on_opened(stores)

    async def _drop(self, prefix: str) -> None:
        if self._on_closing is not None:
            await self._on_closing(self._opened[prefix])
        del self._opened[prefix]


async def open_request_stores(request: Request, tenancy: Tenancy | None) -> None:
    """Open the store set of the request's tenant when it isn't, and close those of tenants no longer provisioned
    (TPR-07, TPR-08).
    """  # noqa: D205 - one sentence
    if tenancy is None:
        return
    sets: TenantStoreSets = request.app.state.tenant_stores
    await sets.retain(frozenset(index_prefix(tenant, tenancy) for tenant in tenancy.tenants))
    tenant: str | None = getattr(request.state, "tenant", None)
    if tenant is not None:
        await sets.ensure(index_prefix(tenant, tenancy))


async def load_models(store: TypedefStore, audits: AtlasAuditService, models_dirs: Sequence[Path]) -> None:
    """Load the models directories in order, changes audited, the start's writes held to one (ADA-03, DD-316, MDD-01).

    One write per change adds a store refresh each to the start, minutes for Atlas's whole catalogue — long
    enough for the container's health check to give up before the server answers.
    """
    boot_audits = BufferedTypeDefAuditListener(audits)
    store.change_listeners.append(boot_audits)
    loader = ModelLoader(store)
    for models_dir in models_dirs:
        await loader.load(models_dir)
    await boot_audits.flush()


def stores(request: Request) -> TenantStores:
    """The store set of the request's tenant: the default without one or for the operator organization (TSS-06).

    Raises:
        AtlasError: ``INTERNAL_ERROR`` when the tenant has no store set open; 15.1 refuses a tenant that isn't
            provisioned, so this is a server fault, and it answers the Atlas error body like every other refusal
            (SVC-01, DD-793).
    """
    tenant: str | None = getattr(request.state, "tenant", None)
    prefix = index_prefix(tenant, request.app.state.tenancy)
    opened: Mapping[str, TenantStores] = request.app.state.tenant_stores
    if prefix not in opened:
        msg = f"no store set is open for tenant {tenant}"
        raise AtlasError(AtlasErrorCode.INTERNAL_ERROR, msg)
    return opened[prefix]
