import base64
import json
import time
from typing import Dict, List, Optional

from ..config import settings

try:
    from openai import APIError, OpenAI, RateLimitError
except Exception:  # pragma: no cover
    OpenAI = None
    APIError = Exception
    RateLimitError = Exception


def _make_client():
    if OpenAI is None:
        raise RuntimeError("openai package not installed")
    if not settings.openai_api_key:
        raise RuntimeError("OPENAI_API_KEY not configured")
    try:
        return OpenAI(api_key=settings.openai_api_key)
    except TypeError as exc:
        raise RuntimeError(
            "OpenAI client init failed (likely version mismatch). Please run: "
            "pip install --upgrade --force-reinstall openai==1.46.0 httpx==0.27.2"
        ) from exc


SYSTEM = (
    "You extract patient demographics precisely from arbitrary clinical documents. "
    "Return strict JSON with keys: patient_first_name, patient_last_name, patient_dob. "
    "Use ISO YYYY-MM-DD for date of birth when the source unambiguously specifies a date; otherwise null. "
    "Only emit JSON, no extra text."
)


def _build_user_prompt(text: str) -> str:
    return (
        "Extract patient first name, last name, and date of birth from the text below.\n"
        "If any field is not present, return null for that field.\n"
        "Text begins:\n" + text
    )


def extract_patient_fields_llm(text: str, *, max_chars: int = 8000, timeout_s: float = 20.0) -> Dict[str, Optional[str]]:
    snippet = text[:max_chars]
    client = _make_client()
    backoff = 1.0
    last_err = None
    for _ in range(4):
        try:
            resp = client.chat.completions.create(
                model=settings.openai_model,
                messages=[
                    {"role": "system", "content": SYSTEM},
                    {"role": "user", "content": _build_user_prompt(snippet)},
                ],
                response_format={"type": "json_object"},
                temperature=0.0,
                max_tokens=300,
                timeout=timeout_s,
            )
            content = resp.choices[0].message.content or "{}"
            data = json.loads(content)
            return {
                "patient_first_name": data.get("patient_first_name"),
                "patient_last_name": data.get("patient_last_name"),
                "patient_dob": data.get("patient_dob"),
            }
        except RateLimitError as exc:  # pragma: no cover - requires live API
            last_err = exc
            time.sleep(backoff)
            backoff *= 2
        except APIError as exc:  # pragma: no cover
            last_err = exc
            break
        except Exception as exc:
            last_err = exc
            break
    raise RuntimeError(f"LLM extraction failed: {last_err}")


def _b64_jpeg(img) -> str:
    import io

    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=80)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def extract_patient_fields_llm_vision(images: List["PIL.Image.Image"], *, timeout_s: float = 25.0) -> Dict[str, Optional[str]]:
    client = _make_client()
    items = [
        {
            "type": "text",
            "text": (
                "Extract patient first name, last name, and date of birth from these document images."
                " Return strict JSON {patient_first_name, patient_last_name, patient_dob} with YYYY-MM-DD date when unambiguous, else null."
            ),
        }
    ]
    for img in images[:2]:
        b64 = _b64_jpeg(img)
        items.append({"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}", "detail": "low"}})
    backoff = 1.0
    last_err = None
    for _ in range(4):
        try:
            resp = client.chat.completions.create(
                model=settings.openai_model,
                messages=[
                    {"role": "system", "content": SYSTEM},
                    {"role": "user", "content": items},
                ],
                response_format={"type": "json_object"},
                temperature=0.0,
                max_tokens=300,
                timeout=timeout_s,
            )
            content = resp.choices[0].message.content or "{}"
            data = json.loads(content)
            return {
                "patient_first_name": data.get("patient_first_name"),
                "patient_last_name": data.get("patient_last_name"),
                "patient_dob": data.get("patient_dob"),
            }
        except RateLimitError as exc:  # pragma: no cover
            last_err = exc
            time.sleep(backoff)
            backoff *= 2
        except APIError as exc:  # pragma: no cover
            last_err = exc
            break
        except Exception as exc:
            last_err = exc
            break
    raise RuntimeError(f"LLM vision extraction failed: {last_err}")
