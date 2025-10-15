#!/usr/bin/env python3
"""
Simple smoke test against a running local server using the in-memory store.

Usage:
  python scripts/smoke_local.py --base-url http://localhost:8000 --timeout 5 \
    [--expected-backend memory] [--no-backend-check]

Exits non-zero if the server is not reachable, health check fails, or any step fails.
"""
import sys
import time
import argparse
from typing import Any, Dict

try:
    import requests
except Exception as e:  # pragma: no cover
    print("[ERR] This script requires the 'requests' package.")
    print("      Install it with: pip install requests")
    sys.exit(2)


def die(msg: str, code: int = 1):
    print(f"[ERR] {msg}")
    sys.exit(code)


def main() -> int:
    parser = argparse.ArgumentParser(description="Smoke test local GenHealth API")
    parser.add_argument("--base-url", default="http://localhost:8000", help="Base URL of the API")
    parser.add_argument("--timeout", type=int, default=5, help="HTTP timeout in seconds")
    parser.add_argument("--expected-backend", default="memory", help="Expected backend reported by /health (memory|firestore)")
    parser.add_argument("--no-backend-check", action="store_true", help="Skip backend check against /health")
    args = parser.parse_args()

    base = args.base_url.rstrip("/")

    # 1) Health
    try:
        r = requests.get(f"{base}/health", timeout=args.timeout)
    except requests.RequestException:
        die(f"Cannot reach server at {base}. Is it running?")
    if r.status_code != 200:
        die(f"/health returned {r.status_code}: {r.text}")
    health: Dict[str, Any] = {}
    try:
        health = r.json()
    except Exception:
        die("/health did not return JSON")
    backend = str(health.get("backend"))
    env = str(health.get("env"))
    print(f"[OK] Health: backend={backend}, env={env}")
    if not args.no_backend_check and backend != args.expected_backend:
        die(
            f"Expected backend={args.expected_backend} but got {backend}. "
            f"Set DATA_BACKEND={args.expected_backend} and restart, or pass --no-backend-check.",
            code=3,
        )

    # 2) Create order
    payload = {
        "patient_first_name": "Smoke",
        "patient_last_name": "Test",
        "patient_dob": "1990-01-01",
        "description": "smoke-test",
    }
    r = requests.post(f"{base}/api/v1/orders", json=payload, timeout=args.timeout)
    if r.status_code != 201:
        die(f"Create failed: {r.status_code} {r.text}")
    created = r.json()
    oid = created.get("id")
    if not oid:
        die("Create did not return an id")
    print(f"[OK] Created order id={oid}")

    # 3) Get order
    r = requests.get(f"{base}/api/v1/orders/{oid}", timeout=args.timeout)
    if r.status_code != 200:
        die(f"Get failed: {r.status_code} {r.text}")
    print("[OK] Fetched order")

    # 4) List orders
    r = requests.get(f"{base}/api/v1/orders", params={"limit": 5}, timeout=args.timeout)
    if r.status_code != 200:
        die(f"List failed: {r.status_code} {r.text}")
    print("[OK] Listed orders")

    # 5) Update order
    r = requests.put(f"{base}/api/v1/orders/{oid}", json={"status": "processing"}, timeout=args.timeout)
    if r.status_code != 200 or r.json().get("status") != "processing":
        die(f"Update failed: {r.status_code} {r.text}")
    print("[OK] Updated order")

    # 6) Delete order
    r = requests.delete(f"{base}/api/v1/orders/{oid}", timeout=args.timeout)
    if r.status_code != 204:
        die(f"Delete failed: {r.status_code} {r.text}")
    print("[OK] Deleted order")

    print("\nSmoke test passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
