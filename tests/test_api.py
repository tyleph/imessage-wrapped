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


def test_pairing(tmp_path, monkeypatch):
    from backend.app.pairing import Pair

    monkeypatch.setattr(api, "PRIVATE", tmp_path)
    pair = Pair("phone.test:8766")
    mac = TestClient(
        api.create(pair=pair),
        base_url="http://localhost:8765",
        headers={"x-wrapped": "1"},
    )
    phone = TestClient(
        api.create(phone=True, pair=pair),
        base_url="https://phone.test:8766",
        headers={"x-wrapped": "1"},
    )
    path = "/api/years/2025"
    assert phone.get(path).status_code == 403
    assert mac.post("/api/invite").json().startswith("data:image")
    ticket = pair.ticket
    code = phone.post("/api/claim", content=ticket).json()
    assert phone.post("/api/claim", content=ticket).status_code == 403
    assert phone.get(path).status_code == 403
    assert mac.post("/api/approve", content=code).is_success
    assert phone.get(path).is_success
    assert phone.delete(path).status_code == 405
    assert mac.post("/api/disconnect").is_success
    assert phone.get(path).status_code == 403
    mac.post("/api/invite")
    pair.expires = 0
    assert phone.post("/api/claim", content=pair.ticket).status_code == 403
