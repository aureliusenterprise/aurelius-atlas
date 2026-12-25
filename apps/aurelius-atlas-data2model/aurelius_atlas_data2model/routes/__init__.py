"""The endpoints the composition root mounts: health, discovery, extraction (DD-209)."""

from aurelius_atlas_data2model.routes.discovery import build_discovery_router
from aurelius_atlas_data2model.routes.extract import EXTRACT, build_router
from aurelius_atlas_data2model.routes.health import HEALTH

__all__ = ["EXTRACT", "HEALTH", "build_discovery_router", "build_router"]
