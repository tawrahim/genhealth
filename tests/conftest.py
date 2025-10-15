import os
import sys
import pathlib
import pytest

# Ensure project root is on sys.path for `import app`
ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _apply_env_overrides(monkeypatch, overrides):
    # Map Settings fields to env var names (uppercase)
    for k, v in overrides.items():
        env_key = k.upper()
        monkeypatch.setenv(env_key, str(v))


@pytest.fixture()
def make_app(monkeypatch):
    def _make(**overrides):
        # Default to local + memory if not specified
        defaults = {"environment": "local", "data_backend": "memory"}
        merged = {**defaults, **overrides}
        _apply_env_overrides(monkeypatch, merged)
        # Reset cached settings and create app
        from app.config import get_settings
        get_settings.cache_clear()
        from app.main import create_app
        app = create_app()
        return app
    return _make
