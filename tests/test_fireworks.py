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
        fields = payload["response_format"]["json_schema"]["schema"]["properties"]
        book = {field: "Fictional " + field for field in fields}
        if "insideJoke" in fields:
            book["insideJokeEvidence"] = "cereal soup"
            book["unhingedEvidence"] = "this line never existed"
        return dict(inputs=1100, outputs=50, text=json.dumps(book))

    monkeypatch.setattr(fw, "complete", fake)
    return c, path + "/" + data["id"] + "/ai", data, calls


def generate(c, p, sel):
    preview = c.post(p + "/preview", json=sel).json()
    r = c.post(
        p + "/generate", json=dict(**sel, approval=preview["approval"], confirmed=True)
    )
    return preview, r


def test_preview_binding_and_cache(setup):
    c, p, d, calls = setup
    assert c.post(p + "/preview", json=dict(clips=["no"])).status_code == 422
    prev = c.post(p + "/preview", json={}).json()
    body = dict(approval=prev["approval"], confirmed=True)
    assert c.post(p + "/generate", json=dict(**body, friends=[1])).status_code == 409
    assert not calls
    assert c.post(p + "/generate", json=body).status_code == 409
    prev, r = generate(c, p, {})
    assert r.is_success and calls[0]["reasoning_effort"] == "none"
    assert calls[0]["messages"] == prev["requests"][0]["messages"]
    prev, r = generate(c, p, {})
    assert prev["cached"] and not prev["requests"] and r.json()["cost"] == 0
    assert len(calls) == 1
    status = c.get(p).json()
    assert "fictional-only" not in str(status)
    assert status["spent"] == 0.000065
    assert c.delete(p).is_success
    assert c.get(p).json() == dict(status, result=None, hasCache=False)


def test_individual_then_overall_and_incremental_cache(setup):
    c, p, d, calls = setup
    sel = dict(friends=[1, 4], conversations=True)
    preview, r = generate(c, p, sel)
    assert r.is_success
    assert len(calls) == 3
    assert len(preview["requests"]) == 3
    for i, slot in enumerate(["1", "4"]):
        assert calls[i]["messages"] == preview["requests"][i]["messages"]
        content = json.loads(calls[i]["messages"][1]["content"])
        assert (
            content["name"] == d["friends"][int(slot)]["name"]
            and "friends" not in content
        )
        assert any(
            " " + content["name"] + " " in line
            for w in content["excerpts"]
            for line in w
        )
        assert (
            sum(content["monthlyExchanges"].values())
            == d["friends"][int(slot)]["count"]
        )
        assert (
            sum(map(len, content["excerpts"]))
            == preview["samples"][slot]["messages"]
            <= 2000
        )
    final = json.loads(calls[-1]["messages"][1]["content"])
    assert set(final["friends"]) == {"1", "4"}
    assert final["friendNames"] == {i: d["friends"][int(i)]["name"] for i in ("1", "4")}
    assert "excerpts" not in str(final)
    assert "dynamic" in final["friends"]["1"]
    story = r.json()["yearbook"]["friendships"]["1"]
    assert "insideJoke" in story and "unhinged" not in story
    assert "Evidence" not in str(story)
    url = p.removesuffix("/ai") + "/replays/ai-1-insideJoke"
    rows = c.get(url).json()
    assert "cereal soup" in rows[story["sources"]["insideJoke"]["focus"]]["text"]
    with pytest.raises(fw.HTTPException):
        api.replay(d["year"], True, d["id"], "ai-1-insideJoke", phone=True)
    assert r.json()["cost"] == 0.000195
    sel["friends"].append(0)
    prev, r = generate(c, p, sel)
    assert len(calls) == 5 and len(prev["requests"]) == 2
    assert prev["samples"]["4"]["cached"]
    prev, r = generate(c, p, sel)
    assert prev["cached"] and len(calls) == 5
    assert r.json()["cost"] == 0
    year = p.split("/" + d["id"])[0]
    assert set(c.get(year).json()["data"]["yearbook"]["friendships"]) == {"0", "1", "4"}
    assert c.delete(p).is_success
    assert c.get(year).json()["data"]["yearbook"] is None
    assert c.get(url).status_code == 404
    assert not c.post(p + "/preview", json=sel).json()["samples"]["1"]["cached"]


def test_resume_after_partial_failure(setup, monkeypatch):
    c, p, d, calls = setup
    good = fw.complete

    def fail_second(key, payload):
        if len(calls) == 1:
            raise fw.HTTPException(429, "rate limit")
        return good(key, payload)

    monkeypatch.setattr(fw, "complete", fail_second)
    sel = dict(friends=[1, 2])
    _, r = generate(c, p, sel)
    assert r.status_code == 429 and c.get(p).json()["result"] is None
    assert "1 of 2" in r.json()["detail"]
    monkeypatch.setattr(fw, "complete", good)
    prev, r = generate(c, p, sel)
    assert prev["samples"]["1"]["cached"]
    assert len(calls) == 3 and r.is_success
    assert "insideJoke" not in r.json()["yearbook"]["friendships"]["1"]


def test_malformed_output_rejected():
    schema = fw.output_format(fw.FRIEND_FIELDS)["json_schema"]["schema"]
    with pytest.raises(ValueError):
        fw.parse_book('{"title":"partial"}', schema)


def test_run_budget_and_local_override(tmp_path):
    assert fw.annual_limit(tmp_path, False) == fw.LIMIT
    (tmp_path / "yearly-budget-usd").write_text("1")
    assert fw.annual_limit(tmp_path, False) == 100_000_000
    assert fw.annual_limit(tmp_path, True) == fw.LIMIT
    texts = {str(i): "😂" * 100 for i in range(2000)}
    windows = [
        dict(
            focus=100,
            rows=[[str(i), "02-01 01:30", True, []] for i in range(j, j + 200)],
        )
        for j in range(0, 2000, 200)
    ]
    jobs = {str(i): (dict(exchanged=2000 + i), windows) for i in range(5)}
    plan = fw.plan_friends(jobs, texts, {})
    assert sum(task[3] for task in plan.values()) + fw.RESERVE <= fw.LIMIT < 10_000_000
    assert all(0 < task[2]["messages"] < 2000 for task in plan.values())
    texts = dict.fromkeys(texts, "hello")
    payload, counts, size = fw.friendship_request(
        {}, windows, texts, fw.MAX_CONTENT_BYTES
    )
    assert counts["messages"] == 2000 and size <= fw.MAX_CONTENT_BYTES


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


def test_sampler_favors_laughs_and_late_nights_without_persisting_text():
    from backend.app.analytics import friendship_windows
    from backend.app.importers import Msg, ME
    from datetime import datetime

    rows = []
    for i in range(15):
        t = datetime(2026, 1, i + 1, 2 if i == 13 else 12).timestamp()
        for j in range(4):
            rows.append(
                Msg(
                    t + j,
                    ME if j % 2 else "fictional",
                    "private fictional phrase",
                    f"{i}-{j}",
                )
            )
    windows = friendship_windows(rows, {"14-1": ["laugh"]})
    assert windows[0]["rows"][windows[0]["focus"]][0] == "14-1"
    assert windows[1]["rows"][0][0] == "13-0"
    assert "private fictional phrase" not in str(windows)
    ids = [row[0] for w in windows for row in w["rows"]]
    assert len(ids) == len(set(ids)) == 60


def test_edited_message_requires_new_preview(tmp_path, monkeypatch):
    monkeypatch.setattr(api, "PRIVATE", tmp_path)
    sent = []
    monkeypatch.setattr(fw, "complete", lambda *args: sent.append(True))
    original = api.message_texts
    edited = False

    def fetch(year, demo, ids):
        texts = original(year, demo, ids)
        if edited:
            texts[ids[0]] = "Edited fictional line"
        return texts

    monkeypatch.setattr(api, "message_texts", fetch)
    c = TestClient(
        api.create(), base_url="http://localhost:8765", headers={"x-wrapped": "1"}
    )
    year = f"/api/years/{date.today().year}"
    data = c.get(year).json()["data"]
    p = year + "/" + data["id"] + "/ai"
    sel = dict(friends=[0], conversations=True)
    preview = c.post(p + "/preview", json=sel).json()
    edited = True
    body = dict(**sel, confirmed=True, approval=preview["approval"])
    assert c.post(p + "/generate", json=body).status_code == 409
    assert not sent
    assert not list(tmp_path.glob("ai-demo-*.json"))


def test_summary_failure_does_not_repeat_friends(setup, monkeypatch):
    c, p, _, calls = setup
    success = fw.complete

    def limited(key, payload):
        if len(calls) == 2:
            raise fw.HTTPException(429, "rate limit")
        return success(key, payload)

    monkeypatch.setattr(fw, "complete", limited)
    sel = dict(friends=[0, 1])
    _, r = generate(c, p, sel)
    assert r.status_code == 429 and "2 of 2" in r.json()["detail"]
    monkeypatch.setattr(fw, "complete", success)
    prev, r = generate(c, p, sel)
    assert r.is_success and len(prev["requests"]) == 1 and len(calls) == 3
    assert prev["requests"][0]["label"] == "Overall personality"


def test_prompt_holds_reject_overspending(setup, monkeypatch):
    c, p, d, calls = setup
    sel = dict(friends=[0, 1], conversations=True)
    monkeypatch.setattr(fw, "annual_limit", lambda folder, demo: fw.RESERVE)
    preview, r = generate(c, p, sel)
    assert preview["blocked"] and r.status_code == 409 and not calls


def test_five_friend_limit_and_profiles(setup):
    c, p, d, calls = setup
    assert c.post(p + "/preview", json={"friends": list(range(6))}).status_code == 422
    assert not calls
    _, r = generate(c, p, dict(friends=[1, 2, 3, 4, 5]))
    yearbook = r.json()["yearbook"]
    assert len(calls) == 6 and len(yearbook["friendships"]) == 5
    assert yearbook["roast"] == "Fictional roast. Fictional punchline."
    assert all(
        story["yourPersonality"] and story["theirPersonality"]
        for story in yearbook["friendships"].values()
    )


def test_matching_joined_evidence_and_multiple_picks():
    windows = [
        dict(focus=0, rows=[[str(i), "05-02 12:00", False, []] for i in range(3)]),
        dict(focus=0, rows=[["3", "06-02 04:00", True, []]]),
    ]
    texts = {
        "0": "is cereal soup?",
        "1": "toast forever",
        "2": "tacos for president",
        "3": "is cereal soup?",
    }
    payload, _, _ = fw.friendship_request({}, windows, texts, fw.MAX_CONTENT_BYTES)
    fields = payload["response_format"]["json_schema"]["schema"]["properties"]
    book = dict.fromkeys(fields, "")
    book.update(
        insideJokeEvidence="200|You is cereal soup? 0|Friend is cereal soup?",
        insideJoke="Breakfast round 2",
        controversialEvidence="2|Friend tacos for president. This is the political debate.",
        controversial="A taco ticket",
        unhingedEvidence="2|unrelated phrase",
        unhinged="unverified",
    )
    story = fw.ground_moments(book, payload)
    assert story["sources"]["insideJoke"]["line"] == 200
    assert story["sources"]["controversial"]["line"] == 2
    assert not any("quote" in field for field in fields)
    assert "unhinged" not in story


def test_roast_joins_two_complete_sentences():
    assert (
        fw.annual_roast("you start every plan. More.", "then disappear!")
        == "You start every plan. Then disappear!"
    )


def test_saved_reports_drop_reworded_moments_and_quote_sources():
    story = dict(
        theirPersonality="Friend – keeper of the calendar",
        dynamic="Friend: hurry up",
        unhinged="Sam announces ‘save my waffles’ in a breakfast debate and Friend replies WOW.",
        unhinged2="Sam says 'save my waffles' at breakfast and Friend fires back WOW.",
        funniest="Friend challenges you to a karaoke duel.",
        quote="Friend",
        quote2="You",
        sources={
            k: dict(line=i * 200)
            for i, k in enumerate(
                ("unhinged", "unhinged2", "funniest", "quote", "quote2")
            )
        },
    )
    state = dict(sid="demo", result=dict(yearbook=dict(friendships={"0": story})))
    report = fw.display_result(state, "demo", [dict(name="Avery Park")])["yearbook"][
        "friendships"
    ]["0"]
    assert report["theirPersonality"] == "Avery Park – keeper of the calendar"
    assert report["dynamic"] == "Avery Park: hurry up"
    assert set(report["sources"]) == {"unhinged", "funniest"}
    assert (
        "unhinged2" not in report and "quote" not in report and "quote2" not in report
    )
    assert "quote" in story


def test_duplicate_citations_never_shift_to_another_date():
    windows = [
        dict(focus=0, rows=[[str(i), f"0{i+1}-03 01:35", False, []]]) for i in range(3)
    ]
    texts = {"0": "save my waffles", "1": "save my waffles", "2": "a karaoke duel"}
    name = "Avery Park"
    payload, _, _ = fw.friendship_request(
        dict(name=name), windows, texts, fw.MAX_CONTENT_BYTES
    )
    book = dict.fromkeys(
        payload["response_format"]["json_schema"]["schema"]["properties"], ""
    )
    book.update(
        unhinged="Friend demands breakfast protection.",
        unhingedEvidence="0|Avery Park save my waffles",
        unhinged2="The midnight bakery crisis returns.",
        unhinged2Evidence="0|save my waffles",
        funniest="An unexpected singing contest.",
        funniestEvidence="400|a karaoke duel",
    )
    report = fw.ground_moments(book, payload)
    assert report["unhinged"] == "Avery Park demands breakfast protection."
    assert report["sources"]["unhinged"]["date"] == "01-03"
    assert set(report["sources"]) == {"unhinged", "funniest"}


def test_name_changes_invalidate_stats_and_portrait_cache(setup, tmp_path):
    c, p, d, calls = setup
    sel = dict(friends=[0], conversations=False)
    prev, r = generate(c, p, sel)
    assert r.is_success
    assert (
        json.loads(prev["requests"][0]["messages"][1]["content"])["name"]
        == d["friends"][0]["name"]
    )
    path = next(tmp_path.glob("demo-*.json"))
    snap = json.loads(path.read_text())
    snap["data"]["friends"][0]["name"] = "Robin Quinn"
    path.write_text(json.dumps(snap))
    prev, r = generate(c, p, sel)
    assert r.is_success and len(calls) == 4
    assert json.loads(calls[-1]["messages"][1]["content"])["friendNames"] == {
        "0": "Robin Quinn"
    }


def test_sponsored_route_is_bound_to_approval(setup, monkeypatch, tmp_path):
    import httpx

    c, p, d, calls = setup
    file = tmp_path / "sponsor.invite"
    file.write_text("lor1.left-on-read-sponsor.example." + "a" * 64)
    file.chmod(0o600)
    host = "https://left-on-read-sponsor.example.workers.dev"
    assert c.get(p).json()["sponsor"] == host
    prev = c.post(p + "/preview", json={}).json()
    file.write_text("lor1.left-on-read-sponsor.example." + "b" * 64)
    assert (
        c.post(
            p + "/generate", json=dict(approval=prev["approval"], confirmed=True)
        ).status_code
        == 409
    )
    monkeypatch.setattr(fw, "complete", real_complete)
    original = httpx.Client.post

    def fake(self, url, **kwargs):
        if not url.startswith("https://"):
            return original(self, url, **kwargs)
        assert kwargs["headers"]["Authorization"] == "Bearer " + "b" * 64
        if url == host + "/balance":
            assert "json" not in kwargs
            return httpx.Response(
                200,
                json=dict(limit=0.10, spent=0.03, reserve=0.01372),
                request=httpx.Request("POST", url),
            )
        assert url == host + "/generate"
        return httpx.Response(402)

    monkeypatch.setattr(httpx.Client, "post", fake)
    assert c.post(p + "/balance").json()["spent"] == 0.03
    assert generate(c, p, {})[1].status_code == 402
    assert c.get(p).json()["spent"] == 0
    assert fw.invite_parts("lor1.left-on-read-sponsor.example/evil." + "a" * 64) is None
