from backend.app import api
from fastapi.testclient import TestClient
from datetime import date
import pytest


def test_flow(tmp_path, monkeypatch):
    monkeypatch.setattr(api, "PRIVATE", tmp_path)
    client = TestClient(api.create(), base_url="http://localhost:8765")
    year = date.today().year
    path = f"/api/years/{year}"
    assert client.get(path).status_code == 403
    client.headers["x-wrapped"] = "1"
    assert client.get(path, headers={"host": "foreign.example"}).status_code == 403
    s = client.get(path).json()["data"]
    assert sum(c["n"] for c in s["cells"]) == s["sent"]
    assert sum(m["count"] for m in s["months"]) == s["count"]
    assert "peak" not in s["friends"][0]
    clip = s["friends"][0]["moments"][0]
    url = f"{path}/{s['id']}/replays/{clip['id']}"
    assert client.get(url).json()[clip["focus"]]["text"]
    assert "refs" not in s
    assert client.post(path + "/refresh").is_success
    assert client.get(url).status_code == 409
    previous = api.read(year, True)
    monkeypatch.setattr(api, "build", lambda *_: 1 / 0)
    with pytest.raises(ZeroDivisionError):
        api.refresh(year, True)
    assert api.read(year, True) == previous
    assert client.delete(path).is_success


def test_loopback_only():
    app = api.create()
    client = TestClient(app, base_url="http://localhost:8765", headers={"x-wrapped": "1"})
    path = "/api/years/2025"
    assert client.get(path, headers={"host": "192.168.1.1:8765"}).status_code == 403
    assert client.post(path + "/refresh", headers={"origin": "https://example.org"}).status_code == 403
    assert not any(route.path.startswith(("/api/claim", "/api/disconnect", "/api/status")) for route in app.routes)
