import re
from datetime import datetime
from typing import Dict, Optional, Tuple


def _normalize_date(parts: Dict[str, int]) -> Optional[str]:
    try:
        return datetime(parts["y"], parts["m"], parts["d"]).strftime("%Y-%m-%d")
    except Exception:
        return None


def _find_dob(text: str) -> Tuple[Optional[str], Optional[str]]:
    patterns = [
        r"\b((?P<y>(19|20)\d{2})[-/](?P<m>0?[1-9]|1[0-2])[-/](?P<d>0?[1-9]|[12]\d|3[01]))\b",
        r"\b((?P<m>0?[1-9]|1[0-2])[-/](?P<d>0?[1-9]|[12]\d|3[01])[-/](?P<y>(19|20)\d{2}))\b",
        r"\b((?P<d>0?[1-9]|[12]\d|3[01])[-/](?P<m>0?[1-9]|1[0-2])[-/](?P<y>(19|20)\d{2}))\b",
        r"\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\s+(0?[1-9]|[12]\d|3[01]),\s+(19|20)\d{2}\b",
    ]
    for pat in patterns[:3]:
        match = re.search(pat, text, flags=re.IGNORECASE)
        if match:
            raw = match.group(0)
            groups = match.groupdict()
            y = int(groups.get("y"))
            month = int(groups.get("m"))
            day = int(groups.get("d"))
            norm = _normalize_date({"y": y, "m": month, "d": day})
            return norm, raw
    match = re.search(patterns[3], text, flags=re.IGNORECASE)
    if match:
        raw = match.group(0)
        try:
            dt = datetime.strptime(raw.replace("Sept", "Sep"), "%b %d, %Y")
        except ValueError:
            try:
                dt = datetime.strptime(raw, "%B %d, %Y")
            except ValueError:
                dt = None
        if dt:
            return dt.strftime("%Y-%m-%d"), raw
        return None, raw
    match = re.search(r"DOB\s*[:\-]\s*([^\n\r]+)", text, flags=re.IGNORECASE)
    if match:
        candidate = match.group(1).strip()
        candidate = re.split(r"\s{2,}|\s\(|\s\[", candidate)[0]
        for pat in patterns:
            inner_match = re.search(pat, candidate, flags=re.IGNORECASE)
            if inner_match:
                raw = inner_match.group(0)
                groups = inner_match.groupdict()
                if groups.get("y"):
                    norm = _normalize_date({"y": int(groups["y"]), "m": int(groups["m"]), "d": int(groups["d"])})
                    return norm, raw
                return None, raw
        return None, candidate
    return None, None


def _find_name(text: str) -> Tuple[Optional[str], Optional[str]]:
    label = re.search(r"Patient\s*(?:Name)?\s*[:\-]\s*([A-Z][A-Za-z\'-]+)\s+([A-Z][A-Za-z\'-]+)", text)
    if label:
        return label.group(1), label.group(2)

    label_rev = re.search(r"Patient\s*(?:Name)?\s*[:\-]\s*([A-Z][A-Za-z\'-]+),\s*([A-Z][A-Za-z\'-]+)", text)
    if label_rev:
        return label_rev.group(2), label_rev.group(1)

    first_last = re.search(
        r"First\s*Name\s*[:\-]\s*([A-Z][A-Za-z\'-]+).*?Last\s*Name\s*[:\-]\s*([A-Z][A-Za-z\'-]+)",
        text,
        flags=re.IGNORECASE | re.DOTALL,
    )
    if first_last:
        return first_last.group(1), first_last.group(2)

    last_first = re.search(
        r"Last\s*Name\s*[:\-]\s*([A-Z][A-Za-z\'-]+).*?First\s*Name\s*[:\-]\s*([A-Z][A-Za-z\'-]+)",
        text,
        flags=re.IGNORECASE | re.DOTALL,
    )
    if last_first:
        return last_first.group(2), last_first.group(1)

    window = re.search(r"Patient[^\n]*\n([^\n]+)", text, flags=re.IGNORECASE)
    if window:
        match = re.search(r"\b([A-Z][a-zA-Z\'-]+)\s+([A-Z][a-zA-Z\'-]+)\b", window.group(1))
        if match:
            return match.group(1), match.group(2)

    match = re.search(r"\b([A-Z][a-zA-Z\'-]+)\s+([A-Z][a-zA-Z\'-]+)\b", text)
    if match:
        return match.group(1), match.group(2)

    return None, None


def extract_patient_fields(text: str) -> dict:
    first, last = _find_name(text)
    dob_norm, dob_raw = _find_dob(text)
    return {
        "patient_first_name": first,
        "patient_last_name": last,
        "patient_dob": dob_norm,
        "patient_dob_raw": dob_raw,
    }
