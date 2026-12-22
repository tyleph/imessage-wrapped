import json
from datetime import date
import pytest
from fastapi.testclient import TestClient
from backend.app import api, fireworks as fw
from backend.app.pairing import Pair

real_complete = fw.complete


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
        slots = json.loads(payload["messages"][1]["content"])["friends"]
        book = dict(
            personality="The Comet",
            description="Fictional description",
            roast="Fictional roast",
        )
        if slots:
            book["friendships"] = {
                k: dict(title="The arc", story="Spring", roast="Burn") for k in slots
            }
        return dict(inputs=1100, outputs=50, text=json.dumps(book))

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
    assert calls[0]["reasoning_effort"] == "none"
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


def test_friend_slots_and_visibility(setup):
    client, path, d, calls = setup
    year = path.split("/" + d["id"])[0]
    sel = dict(friends=[1, 4])
    p = client.post(path + "/preview", json=sel).json()
    payload = json.loads(p["messages"][1]["content"])
    assert set(payload["friends"]) == {"1", "4"}
    assert (
        sum(payload["friends"]["4"]["monthlyExchanges"].values())
        == d["friends"][4]["count"]
    )
    assert "name" not in payload["friends"]["1"]
    assert not payload["clips"]
    assert (
        client.post(
            path + "/generate",
            json=dict(friends=[0], approval=p["approval"], confirmed=True),
        ).status_code
        == 409
    )
    p = client.post(path + "/preview", json=sel).json()
    assert client.post(
        path + "/generate", json=dict(**sel, approval=p["approval"], confirmed=True)
    ).is_success
    book = client.get(year).json()["data"]["yearbook"]
    assert set(book["friendships"]) == {"1", "4"}
    assert len(calls) == 1
    assert client.delete(path).is_success
    assert client.get(year).json()["data"]["yearbook"] is None


def test_wrong_friend_rejected():
    schema = fw.output_format(["2"])["json_schema"]["schema"]
    with pytest.raises(ValueError):
        fw.parse_book(
            json.dumps(
                dict(personality="A", description="B", roast="C", friendships={})
            ),
            schema,
        )


def test_truncated_output_charged_by_usage(setup, monkeypatch):
    import httpx

    c, p, _, _ = setup
    monkeypatch.setattr(fw, "complete", real_complete)
    original = httpx.Client.post

    def truncated(self, url, **kwargs):
        if url != fw.ENDPOINT:
            return original(self, url, **kwargs)
        return httpx.Response(
            200,
            json=dict(
                choices=[dict(finish_reason="length", message=dict(content=None))],
                usage=dict(prompt_tokens=800, completion_tokens=fw.MAX_OUTPUT),
            ),
        )

    monkeypatch.setattr(httpx.Client, "post", truncated)
    ticket = c.post(p + "/preview", json={}).json()["approval"]
    response = c.post(p + "/generate", json=dict(approval=ticket, confirmed=True))
    assert response.status_code == 502
    assert "token limit" in response.json()["detail"]
    assert (
        c.get(p).json()["spent"] == (800 * fw.INPUT + fw.MAX_OUTPUT * fw.OUTPUT) / 1e8
    )
    state = json.loads(next(api.PRIVATE.glob("ai-demo-*.json")).read_text())
    assert state["lastFailure"] == response.json()["detail"]
