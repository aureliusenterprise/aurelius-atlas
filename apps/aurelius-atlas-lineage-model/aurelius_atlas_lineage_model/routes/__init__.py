"""The app's routers: built by factories, mounted by the composition root (``app.py``)."""

from .discovery import build_discovery_router
from .health import HEALTH
from .lineage import build_router

__all__ = ["HEALTH", "build_discovery_router", "build_router"]
