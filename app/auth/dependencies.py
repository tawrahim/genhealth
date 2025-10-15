from dataclasses import dataclass
from typing import Optional

from fastapi import HTTPException, Request, status

from ..config import get_settings

try:
    import firebase_admin
    from firebase_admin import auth as fb_auth, credentials as fb_credentials
except Exception:  # pragma: no cover
    firebase_admin = None
    fb_auth = None
    fb_credentials = None

_firebase_inited = False


def _ensure_firebase() -> None:
    global _firebase_inited
    if _firebase_inited:
        return
    if firebase_admin is None:
        raise RuntimeError("firebase-admin not installed")
    if not firebase_admin._apps:
        firebase_admin.initialize_app()
    _firebase_inited = True


@dataclass
class User:
    uid: str
    email: Optional[str] = None
    roles: Optional[dict] = None


def _parse_bearer(auth_header: Optional[str]) -> Optional[str]:
    if not auth_header:
        return None
    parts = auth_header.split()
    if len(parts) == 2 and parts[0].lower() == "bearer":
        return parts[1]
    return None


async def get_current_user(request: Request) -> User:
    """Validate Firebase ID token. In local env, allow anonymous when absent."""
    token = _parse_bearer(request.headers.get("authorization"))

    settings = get_settings()
    if not token and settings.environment.lower() == "local":
        user = User(uid="anonymous", email=None, roles=None)
        request.state.user = user
        return user

    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing bearer token")

    try:
        _ensure_firebase()
        decoded = fb_auth.verify_id_token(token)  # type: ignore
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid auth token") from exc

    user = User(
        uid=decoded.get("uid"),
        email=decoded.get("email"),
        roles=decoded.get("roles") or decoded.get("claims"),
    )
    request.state.user = user
    return user
