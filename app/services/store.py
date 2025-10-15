from __future__ import annotations

import uuid
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from typing import Dict, List, Optional

from cachetools import TTLCache

from ..dto import OrderCreate, OrderOut, OrderUpdate


class StoreError(Exception):
    pass


@dataclass
class _OrderRecord:
    id: str
    patient_first_name: str
    patient_last_name: str
    patient_dob: str
    description: Optional[str]
    status: str
    created_at: datetime
    updated_at: datetime

    def to_order_out(self) -> OrderOut:
        return OrderOut(**asdict(self))


class InMemoryOrderStore:
    """Simple in-memory store to start; will be replaced by Firestore adapter."""

    def __init__(self):
        self._data: Dict[str, _OrderRecord] = {}

    def create(self, payload: OrderCreate) -> OrderOut:
        now = datetime.now(timezone.utc)
        oid = str(uuid.uuid4())
        rec = _OrderRecord(
            id=oid,
            patient_first_name=payload.patient_first_name.strip(),
            patient_last_name=payload.patient_last_name.strip(),
            patient_dob=payload.patient_dob,
            description=(payload.description or None),
            status=payload.status.value,
            created_at=now,
            updated_at=now,
        )
        self._data[oid] = rec
        return rec.to_order_out()

    def get(self, order_id: str) -> Optional[OrderOut]:
        rec = self._data.get(order_id)
        return rec.to_order_out() if rec else None

    def list(self, limit: int = 50, cursor: Optional[str] = None) -> List[OrderOut]:
        recs = sorted(self._data.values(), key=lambda r: r.created_at, reverse=True)
        return [r.to_order_out() for r in recs[: max(1, min(200, limit))]]

    def update(self, order_id: str, payload: OrderUpdate) -> OrderOut:
        rec = self._data.get(order_id)
        if not rec:
            raise StoreError("Order not found")
        changed = False
        if payload.description is not None:
            rec.description = payload.description
            changed = True
        if payload.status is not None:
            rec.status = payload.status.value
            changed = True
        if changed:
            rec.updated_at = datetime.now(timezone.utc)
        self._data[order_id] = rec
        return rec.to_order_out()

    def delete(self, order_id: str) -> None:
        if order_id not in self._data:
            raise StoreError("Order not found")
        del self._data[order_id]


try:
    from google.api_core.exceptions import NotFound  # type: ignore
    from google.cloud import firestore  # type: ignore
    from google.oauth2 import service_account  # type: ignore
except Exception:  # pragma: no cover - optional dep
    firestore = None
    NotFound = Exception
    service_account = None


class FirestoreOrderStore:
    """Firestore-backed order store.

    Requires GOOGLE_APPLICATION_CREDENTIALS env or default ADC and optional
    project id. Collections are namespaced via prefix (e.g., dev_).
    """

    def __init__(self, project_id: Optional[str] = None, prefix: str = "", credentials_file: Optional[str] = None):
        if firestore is None:
            raise StoreError("google-cloud-firestore is not installed")
        if credentials_file:
            if service_account is None:
                raise StoreError("google.oauth2 not available to load credentials")
            try:
                creds = service_account.Credentials.from_service_account_file(credentials_file)  # type: ignore
            except Exception as exc:
                raise StoreError(f"Failed to load credentials file: {exc}") from exc
            self.client = firestore.Client(project=project_id, credentials=creds)  # type: ignore
        else:
            self.client = firestore.Client(project=project_id)  # type: ignore
        base = f"{prefix}orders" if prefix else "orders"
        self.col = self.client.collection(base)

    def _to_out(self, doc_id: str, data: dict) -> OrderOut:
        return OrderOut(
            id=doc_id,
            patient_first_name=data["patient_first_name"],
            patient_last_name=data["patient_last_name"],
            patient_dob=data["patient_dob"],
            description=data.get("description"),
            status=data["status"],
            created_at=data["created_at"],
            updated_at=data["updated_at"],
        )

    def create(self, payload: OrderCreate) -> OrderOut:
        now = datetime.now(timezone.utc)
        data = {
            "patient_first_name": payload.patient_first_name.strip(),
            "patient_last_name": payload.patient_last_name.strip(),
            "patient_dob": payload.patient_dob,
            "description": payload.description or None,
            "status": payload.status.value,
            "created_at": now,
            "updated_at": now,
        }
        ref = self.col.document()
        ref.set(data)
        return self._to_out(ref.id, data)

    def get(self, order_id: str) -> Optional[OrderOut]:
        doc = self.col.document(order_id).get()
        if not doc.exists:
            return None
        return self._to_out(doc.id, doc.to_dict() or {})

    def list(self, limit: int = 50, cursor: Optional[str] = None) -> List[OrderOut]:
        q = self.col.order_by("created_at", direction=firestore.Query.DESCENDING).limit(
            max(1, min(200, limit))
        )
        docs = q.stream()
        return [self._to_out(d.id, d.to_dict() or {}) for d in docs]

    def update(self, order_id: str, payload: OrderUpdate) -> OrderOut:
        ref = self.col.document(order_id)
        doc = ref.get()
        if not doc.exists:
            raise StoreError("Order not found")
        updates: Dict[str, object] = {}
        if payload.description is not None:
            updates["description"] = payload.description
        if payload.status is not None:
            updates["status"] = payload.status.value
        if updates:
            updates["updated_at"] = datetime.now(timezone.utc)
            ref.update(updates)
        new_doc = ref.get()
        return self._to_out(new_doc.id, new_doc.to_dict() or {})

    def delete(self, order_id: str) -> None:
        ref = self.col.document(order_id)
        doc = ref.get()
        if not doc.exists:
            raise StoreError("Order not found")
        ref.delete()


class CachedOrderStore:
    """Wraps an order store with simple in-process TTL caches."""

    def __init__(self, underlying, ttl_seconds: int = 30, maxsize: int = 1024):
        self._u = underlying
        self._get_cache: TTLCache = TTLCache(maxsize=maxsize, ttl=ttl_seconds)
        self._list_cache: TTLCache = TTLCache(maxsize=maxsize, ttl=ttl_seconds)

    def create(self, payload: OrderCreate) -> OrderOut:
        out = self._u.create(payload)
        self._get_cache.clear()
        self._list_cache.clear()
        return out

    def get(self, order_id: str):
        key = order_id
        if key in self._get_cache:
            return self._get_cache[key]
        out = self._u.get(order_id)
        if out:
            self._get_cache[key] = out
        return out

    def list(self, limit: int = 50, cursor: Optional[str] = None):
        key = (int(limit), cursor or "")
        if key in self._list_cache:
            return self._list_cache[key]
        out = self._u.list(limit=limit, cursor=cursor)
        self._list_cache[key] = out
        return out

    def update(self, order_id: str, payload: OrderUpdate) -> OrderOut:
        out = self._u.update(order_id, payload)
        self._get_cache.pop(order_id, None)
        self._list_cache.clear()
        return out

    def delete(self, order_id: str) -> None:
        self._u.delete(order_id)
        self._get_cache.pop(order_id, None)
        self._list_cache.clear()
