"""API package exposing versioned routers."""

from .v1.routes import create_v1_router

__all__ = ["create_v1_router"]
