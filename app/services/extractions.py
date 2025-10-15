from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from ..config import settings

try:
    from google.cloud import firestore  # type: ignore
except Exception:  # pragma: no cover
    firestore = None


@dataclass
class ExtractionLog:
    ts: datetime
    user_id: Optional[str]
    user_email: Optional[str]
    filename: Optional[str]
    size_bytes: int
    pages: int
    strategy: str  # heuristic | llm
    status: str  # success | error
    extracted: Dict[str, Any]
    error: Optional[str] = None
    text_snippet: Optional[str] = None
    content_hash: Optional[str] = None


class ExtractionStore:
    def add(self, log: ExtractionLog) -> str:
        raise NotImplementedError


class InMemoryExtractionStore(ExtractionStore):
    def __init__(self) -> None:
        self._items: Dict[str, Dict[str, Any]] = {}
        self._seq = 0

    def add(self, log: ExtractionLog) -> str:
        self._seq += 1
        key = str(self._seq)
        self._items[key] = asdict(log)
        return key


class FirestoreExtractionStore(ExtractionStore):
    def __init__(self, project_id: Optional[str] = None, prefix: str = "", credentials=None) -> None:
        if firestore is None:
            raise RuntimeError("google-cloud-firestore not installed")
        self.client = firestore.Client(project=project_id, credentials=credentials)  # type: ignore
        base = f"{prefix}extractions" if prefix else "extractions"
        self.col = self.client.collection(base)

    def add(self, log: ExtractionLog) -> str:
        doc = asdict(log)
        ref = self.col.document()
        ref.set(doc)
        return ref.id


def build_extraction_store():
    if settings.data_backend.lower() == "firestore":
        try:
            credentials = None
            if settings.google_credentials_file:
                from google.oauth2 import service_account  # type: ignore

                credentials = service_account.Credentials.from_service_account_file(
                    settings.google_credentials_file
                )
            return FirestoreExtractionStore(
                project_id=settings.google_project_id,
                prefix=settings.firestore_prefix,
                credentials=credentials,
            )
        except Exception as exc:
            print(f"[WARN] Extraction FS store unavailable, using memory: {exc}")
    return InMemoryExtractionStore()
