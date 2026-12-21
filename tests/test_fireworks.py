import json
from datetime import date
import pytest
from fastapi.testclient import TestClient
from backend.app import api, fireworks as fw
from backend.app.pairing import Pair


@pytest.fixture
def setup(tmp_path, monkeypatch):
    monkeypatch.setattr(api, "PRIVATE", tmp_path)
    monkeypatch.setenv("FIREWORKS_API_KEY", "fictional-only")
    path = f"/api/years/{date.today().year}"
    c = TestClient(
        api.create(), base_url="http://localhost:8765", headers={"x-wrapped": "1"}
    )
    data = c.get(path).json()["data"]
    calls = []

    def fake(key, payload):
        calls.append(payload)
        return dict(inputs=1100, outputs=50, text="Fictional roast")

    monkeypatch.setattr(fw, "complete", fake)
    return c, path + "/" + data["id"] + "/ai", data, calls


def test_preview_binding_and_cache(setup):
    c, p, d, calls = setup
    clips = [d["moments"][0]["id"]]
    prev = c.post(p + "/preview", json=dict(clips=[])).json()
    assert not json.loads(prev["messages"][1]["content"])["clips"]
    body = dict(clips=clips, approval=prev["approval"], confirmed=True)
    assert c.post(p + "/generate", json=body).status_code == 409
    assert not calls
    prev = c.post(p + "/preview", json=dict(clips=clips)).json()
    body["approval"] = prev["approval"]
    assert json.loads(prev["messages"][1]["content"])["clips"][0]["lines"]
    assert c.post(p + "/generate", json=body).is_success
    assert calls[0]["messages"] == prev["messages"]
    assert c.post(p + "/generate", json=body).status_code == 409
    prev = c.post(p + "/preview", json=dict(clips=clips)).json()
    assert prev["cached"]
    body["approval"] = prev["approval"]
    assert c.post(p + "/generate", json=body).is_success
    assert len(calls) == 1
    status = c.get(p).json()
    assert "fictional-only" not in str(status)
    assert status["spent"] == 0.000065
    assert c.delete(p).is_success
    assert c.get(p).json() == dict(status, result=None)


def test_failed_requests_reserved_and_capped(setup, monkeypatch):
    c, p, d, calls = setup

    def timeout(*args):
        calls.append(True)
        raise fw.HTTPException(502, "timeout")

    monkeypatch.setattr(fw, "complete", timeout)

    def send():
        return c.post(
            p + "/generate",
            json=dict(
                confirmed=True,
                approval=c.post(p + "/preview", json={}).json()["approval"],
            ),
        )

    for _ in range(fw.LIMIT // fw.RESERVE):
        assert send().status_code == 502
    assert send().status_code == 409
    assert len(calls) == fw.LIMIT // fw.RESERVE
    assert c.get(p).json()["spent"] < 0.10


def test_no_routes_on_phone():
    app = api.create(phone=True, pair=Pair("phone.test"))
    assert not any("/ai" in route.path for route in app.routes)


def test_provider_contract(monkeypatch):
    import httpx

    def fake(self, url, json, headers):
        assert url == fw.ENDPOINT and headers["Authorization"] == "Bearer example"
        return httpx.Response(
            200,
            request=httpx.Request("POST", url),
            json=dict(
                choices=[dict(message=dict(content="Hello"))],
                usage=dict(prompt_tokens=8, completion_tokens=1),
            ),
        )

    monkeypatch.setattr(httpx.Client, "post", fake)
    assert fw.complete("example", {})["text"] == "Hello"
