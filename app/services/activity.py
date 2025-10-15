from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from fastapi import Request

from ..config import settings

try:
    from google.cloud import firestore  # type: ignore
except Exception:  # pragma: no cover
    firestore = None


@dataclass
class ActivityLog:
    ts: datetime
    method: str
    path: str
    status: int
    duration_ms: int
    ip: Optional[str]
    user_agent: Optional[str]
    user_id: Optional[str]
    user_email: Optional[str]


class ActivityLogger:
    def log(self, entry: ActivityLog) -> None:
        raise NotImplementedError


class InMemoryActivityLogger(ActivityLogger):
    def __init__(self) -> None:
        self.buffer: list[Dict[str, Any]] = []

    def log(self, entry: ActivityLog) -> None:
        self.buffer.append(asdict(entry))


class FirestoreActivityLogger(ActivityLogger):
    def __init__(self, project_id: Optional[str] = None, prefix: str = "") -> None:
        if firestore is None:
            raise RuntimeError("google-cloud-firestore is not installed")
        self.client = firestore.Client(project=project_id)  # type: ignore
        base = f"{prefix}activity_logs" if prefix else "activity_logs"
        self.col = self.client.collection(base)

    def log(self, entry: ActivityLog) -> None:
        self.col.add(asdict(entry))


def build_activity_logger() -> ActivityLogger:
    if settings.data_backend.lower() == "firestore":
        try:
            return FirestoreActivityLogger(
                project_id=settings.google_project_id, prefix=settings.firestore_prefix
            )
        except Exception as exc:
            print(f"[WARN] Activity Firestore logger unavailable, using memory: {exc}")
    return InMemoryActivityLogger()


def get_client_ip(request: Request) -> Optional[str]:
    xff = request.headers.get("x-forwarded-for")
    if xff:
        return xff.split(",")[0].strip()
    client = request.client
    return client.host if client else None
