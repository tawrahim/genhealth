from fastapi.testclient import TestClient


def test_rate_limit_general(make_app):
    app = make_app(
        environment="local",
        data_backend="memory",
        rate_limit_enabled=True,
        rate_limit_rpm=2,
        rate_limit_burst=0,
    )
    client = TestClient(app)

    # Two requests ok
    assert client.get("/api/v1/orders").status_code == 200
    assert client.get("/api/v1/orders").status_code == 200
    # Third within the same window should be 429
    r = client.get("/api/v1/orders")
    assert r.status_code == 429


def test_cached_store_unit():
    from app.dto import OrderCreate
    from app.services import CachedOrderStore, InMemoryOrderStore

    class CountingStore(InMemoryOrderStore):
        def __init__(self):
            super().__init__()
            self.get_calls = 0
            self.list_calls = 0

        def get(self, order_id: str):
            self.get_calls += 1
            return super().get(order_id)

        def list(self, limit: int = 50, cursor=None):
            self.list_calls += 1
            return super().list(limit=limit, cursor=cursor)

    base = CountingStore()
    cached = CachedOrderStore(base, ttl_seconds=60, maxsize=128)
    # create an order
    out = base.create(OrderCreate(patient_first_name="X", patient_last_name="Y", patient_dob="2000-01-01"))
    oid = out.id
    # first get: miss
    _ = cached.get(oid)
    # second get: hit
    _ = cached.get(oid)
    assert base.get_calls == 1
    # list twice: second is hit
    _ = cached.list(limit=10)
    _ = cached.list(limit=10)
    assert base.list_calls == 1


def test_extract_caching(make_app, tmp_path):
    # Skip if PDF parser is unavailable in this environment
    try:
        import pypdf  # noqa: F401
    except Exception:
        import pytest
        pytest.skip("pypdf not installed; skipping extraction cache test")
    # Build a small valid text PDF that pypdf can parse (no external deps)
    def make_pdf(path, lines, font_size=12):
        def esc(s):
            return s.replace('\\', r'\\').replace('(', r'\(').replace(')', r'\)')

        y_start = 750
        lh = 18
        cmds = ["BT", f"/F1 {font_size} Tf", f"72 {y_start} Td"]
        first = True
        for line in lines:
            if not first:
                cmds.append(f"0 -{lh} Td")
            first = False
            cmds.append(f"({esc(line)}) Tj")
        cmds.append("ET")
        stream_data = ("\n".join(cmds) + "\n").encode("latin-1")

        objects = []
        objects.append("1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n")
        objects.append("2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n")
        objects.append("3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>\nendobj\n")
        objects.append("4 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n")
        objects.append(b"5 0 obj\n<< /Length " + str(len(stream_data)).encode('latin-1') + b" >>\nstream\n" + stream_data + b"endstream\nendobj\n")

        header = b"%PDF-1.4\n"
        buf = bytearray(header)
        offsets = [0]
        for obj in objects:
            offsets.append(len(buf))
            if isinstance(obj, bytes):
                buf += obj
            else:
                buf += obj.encode('latin-1')
        startxref = len(buf)
        # xref table
        xref = ["xref\n", f"0 {len(offsets)}\n", "0000000000 65535 f \n"]
        for off in offsets[1:]:
            xref.append(f"{off:010d} 00000 n \n")
        buf += ("".join(xref)).encode('latin-1')
        trailer = f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{startxref}\n%%EOF\n".encode('latin-1')
        buf += trailer
        path.write_bytes(buf)

    sample = tmp_path / "sample_extract.pdf"
    make_pdf(sample, [
        "Patient Name: Alice Smith",
        "DOB: 1990-05-12",
        "Description: CBC"
    ])

    app = make_app(
        environment="local",
        data_backend="memory",
        rate_limit_enabled=False,
        extract_cache_ttl_seconds=600,
    )
    client = TestClient(app)

    def post_once():
        with open(sample, "rb") as f:
            return client.post("/api/v1/extract/patient", files={"file": (sample.name, f, "application/pdf")})

    r1 = post_once()
    assert r1.status_code == 200
    h1 = r1.json().get("content_hash")
    r2 = post_once()
    assert r2.status_code == 200
    h2 = r2.json().get("content_hash")
    assert h1 == h2
