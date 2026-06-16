"""Root application entrypoint.

This keeps project startup consistent with common repository layouts:
    uvicorn main:app --reload --port 8000
"""

from api.main import app

__all__ = ["app"]
