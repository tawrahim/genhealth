from __future__ import annotations

from typing import List, Optional

from fastapi import (
    APIRouter,
    Depends,
    File,
    HTTPException,
    Request,
    UploadFile,
    status,
)
from fastapi.responses import JSONResponse

from ...auth import User, get_current_user
from ...dto import OrderCreate, OrderOut, OrderUpdate
from ...services import (
    ExtractionLog,
    StoreError,
    extract_patient_fields,
    extract_patient_fields_llm,
    extract_patient_fields_llm_vision,
)


def create_v1_router(store, settings, extraction_store) -> APIRouter:
    """Construct the v1 API router with injected dependencies."""
    router = APIRouter(prefix="/api/v1")

    @router.post("/orders", response_model=OrderOut, status_code=status.HTTP_201_CREATED, tags=["orders"])
    def create_order(payload: OrderCreate, user: User = Depends(get_current_user)):
        try:
            return store.create(payload)
        except StoreError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.get("/orders/{order_id}", response_model=OrderOut, tags=["orders"])
    def get_order(order_id: str, user: User = Depends(get_current_user)):
        order = store.get(order_id)
        if not order:
            raise HTTPException(status_code=404, detail="Order not found")
        return order

    @router.get("/orders", response_model=List[OrderOut], tags=["orders"])
    def list_orders(limit: int = 50, cursor: Optional[str] = None, user: User = Depends(get_current_user)):
        return store.list(limit=limit, cursor=cursor)

    @router.put("/orders/{order_id}", response_model=OrderOut, tags=["orders"])
    def update_order(order_id: str, payload: OrderUpdate, user: User = Depends(get_current_user)):
        try:
            return store.update(order_id, payload)
        except StoreError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @router.delete("/orders/{order_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["orders"])
    def delete_order(order_id: str, user: User = Depends(get_current_user)):
        try:
            store.delete(order_id)
            return JSONResponse(status_code=status.HTTP_204_NO_CONTENT, content=None)
        except StoreError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @router.post("/extract/patient", tags=["documents"])
    async def extract_patient(
        request: Request,
        file: UploadFile = File(...),
        strategy: str = "heuristic",
        user: User = Depends(get_current_user),
    ):
        if file.content_type not in ("application/pdf", "application/octet-stream"):
            raise HTTPException(status_code=400, detail="Only PDF files are supported")

        content = await file.read()
        max_bytes = settings.max_upload_mb * 1024 * 1024
        if len(content) > max_bytes:
            raise HTTPException(status_code=413, detail=f"File too large (>{settings.max_upload_mb}MB)")

        try:
            from pypdf import PdfReader  # type: ignore
        except Exception as exc:  # pragma: no cover - optional dependency
            raise HTTPException(status_code=500, detail="PDF parser not available") from exc

        try:
            reader = PdfReader(__import__("io").BytesIO(content))
            text_parts = []
            for page in reader.pages[:5]:
                text_parts.append(page.extract_text() or "")
            text = "\n".join(text_parts).strip()
        except Exception as exc:
            raise HTTPException(status_code=400, detail="Failed to read PDF") from exc

        pages = len(reader.pages)
        if strategy not in ("heuristic", "llm"):
            raise HTTPException(status_code=400, detail="strategy must be 'heuristic' or 'llm'")

        fields = None
        if strategy == "llm":
            try:
                if text:
                    fields = extract_patient_fields_llm(text)
                else:
                    try:
                        import io

                        import PIL.Image  # type: ignore
                        import pypdfium2 as pdfium  # type: ignore
                    except Exception as exc:
                        raise HTTPException(
                            status_code=500,
                            detail="Vision path unavailable (pypdfium2/Pillow not installed)",
                        ) from exc
                    pdf = pdfium.PdfDocument(io.BytesIO(content))
                    images = []
                    for i in range(min(2, len(pdf))):
                        page = pdf[i]
                        bitmap = page.render(scale=150 / 72).to_pil()
                        images.append(bitmap)
                    fields = extract_patient_fields_llm_vision(images)
            except HTTPException:
                raise
            except Exception as exc:
                print(f"[WARN] LLM extraction failed, falling back: {exc}")
                fields = extract_patient_fields(text or "")
        else:
            fields = extract_patient_fields(text or "")

        snippet = None
        if settings.extract_save_text_snippet and text:
            snippet = text[: max(0, settings.extract_snippet_chars)]

        import hashlib

        content_hash = hashlib.sha256(content).hexdigest()
        state = request.app.state
        if not hasattr(state, "_extract_cache"):
            from cachetools import TTLCache

            state._extract_cache = TTLCache(maxsize=256, ttl=max(60, settings.extract_cache_ttl_seconds))
        cache_key = f"{strategy}:{content_hash}"
        cache = state._extract_cache
        if cache_key in cache:
            fields = cache[cache_key]

        try:
            log_id = extraction_store.add(
                ExtractionLog(
                    ts=__import__("datetime").datetime.now(__import__("datetime").timezone.utc),
                    user_id=getattr(user, "uid", None),
                    user_email=getattr(user, "email", None),
                    filename=getattr(file, "filename", None),
                    size_bytes=len(content),
                    pages=pages,
                    strategy=strategy,
                    status="success",
                    extracted=fields or {},
                    text_snippet=snippet,
                    content_hash=content_hash,
                )
            )
        except Exception as exc:
            print(f"[WARN] Failed to persist extraction log: {exc}")
            log_id = None

        if fields is not None and cache_key not in cache:
            cache[cache_key] = fields

        return {
            "id": log_id,
            "extracted": fields,
            "pages": pages,
            "strategy": strategy,
            "content_hash": content_hash,
        }

    return router
