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
    peak = s["friends"][0]["peak"]
    url = f"{path}/{s['id']}/replays/{peak['id']}"
    assert len(client.get(url).json()) == peak["count"]
    assert "refs" not in s
    assert client.post(path + "/refresh").is_success
    assert client.get(url).status_code == 409
    previous = api.read(year, True)
    monkeypatch.setattr(api, "build", lambda *_: 1 / 0)
    with pytest.raises(ZeroDivisionError):
        api.refresh(year, True)
    assert api.read(year, True) == previous
    assert client.delete(path).is_success
