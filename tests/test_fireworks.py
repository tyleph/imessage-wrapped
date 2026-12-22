import json
from datetime import date
import pytest
from fastapi.testclient import TestClient
from backend.app import api, fireworks as fw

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
        book = {
            field: "Fictional " + field if spec["minLength"] else ""
            for field, spec in fields.items()
        }
        if "insideJoke" in fields:
            excerpts = json.loads(payload["messages"][1]["content"])["excerpts"]
            match = next(
                (row for w in excerpts for row in w if "cereal soup" in row[3]), None
            )
            if match:
                book["insideJokeEvidence"] = f"{match[0]}|cereal soup"
                book["insideJoke"] = "Another round of the cereal soup debate."
            book["unhingedEvidence"] = "999999"
        return dict(inputs=1100, outputs=50, text=json.dumps(book))

    monkeypatch.setattr(fw, "complete", fake)
    return c, path + "/" + data["id"] + "/ai", data, calls


def generate(c, p, sel):
    prepared = c.post(p + "/prepare", json=sel).json()
    r = c.post(
        p + "/generate", json=dict(**sel, approval=prepared["approval"], confirmed=True)
    )
    return prepared, r


def test_preparation_binding_and_cache(setup):
    c, p, d, calls = setup
    assert c.post(p + "/prepare", json=dict(clips=["no"])).status_code == 422
    prev = c.post(p + "/prepare", json={}).json()
    body = dict(approval=prev["approval"], confirmed=True)
    assert c.post(p + "/generate", json=dict(**body, friends=[1])).status_code == 409
    assert not calls
    assert c.post(p + "/generate", json=body).status_code == 409
    prev, r = generate(c, p, {})
    assert r.is_success and calls[0]["reasoning_effort"] == "none"
    assert set(prev) == {"approval", "cached", "sponsor"}
    prev, r = generate(c, p, {})
    assert prev["cached"] and r.json()["cost"] == 0
    assert len(calls) == 1
    status = c.get(p).json()
    assert "fictional-only" not in str(status)
    assert status["spent"] == 0.000065
    assert c.delete(p).is_success
    assert c.get(p).json() == dict(status, result=None, hasCache=False)


def test_individual_then_overall_and_incremental_cache(setup):
    c, p, d, calls = setup
    sel = dict(friends=[1, 4], conversations=True)
    prepared, r = generate(c, p, sel)
    assert r.is_success
    assert len(calls) == 3
    assert set(prepared) == {"approval", "cached", "sponsor"}
    assert not any(route.path.endswith("/ai/preview") for route in c.app.routes)
    for i, slot in enumerate(["1", "4"]):
        content = json.loads(calls[i]["messages"][1]["content"])
        assert (
            content["name"] == d["friends"][int(slot)]["name"]
            and "friends" not in content
        )
        assert any(line[2] == "contact" for w in content["excerpts"] for line in w)
        assert set(content) - {"profileScenes", "topicDays"} == {
            "name",
            "year",
            "format",
            "excerpts",
        }
        assert 0 < sum(map(len, content["excerpts"])) <= 2000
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
    assert r.json()["cost"] == 0.000195
    sel["friends"].append(0)
    prev, r = generate(c, p, sel)
    assert len(calls) == 5
    assert (
        json.loads(calls[3]["messages"][1]["content"])["name"]
        == d["friends"][0]["name"]
    )
    prev, r = generate(c, p, sel)
    assert prev["cached"] and len(calls) == 5
    assert r.json()["cost"] == 0
    year = p.split("/" + d["id"])[0]
    assert set(c.get(year).json()["data"]["yearbook"]["friendships"]) == {"0", "1", "4"}
    assert c.delete(p).is_success
    assert c.get(year).json()["data"]["yearbook"] is None
    assert c.get(url).status_code == 404
    assert not c.post(p + "/prepare", json=sel).json()["cached"]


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
    assert (
        json.loads(calls[1]["messages"][1]["content"])["name"]
        == d["friends"][2]["name"]
    )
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
                approval=c.post(p + "/prepare", json={}).json()["approval"],
            ),
        )

    for _ in range(fw.LIMIT // fw.RESERVE):
        assert send().status_code == 502
    assert send().status_code == 409
    assert len(calls) == fw.LIMIT // fw.RESERVE
    assert c.get(p).json()["spent"] < 0.10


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


@pytest.mark.parametrize(
    "finish,detail",
    [("length", "token limit"), ("content_filter", "filtered or declined")],
)
def test_incomplete_provider_output_charged_by_usage(
    setup, monkeypatch, finish, detail
):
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
                choices=[dict(finish_reason=finish, message=dict(content=None))],
                usage=dict(prompt_tokens=800, completion_tokens=fw.MAX_OUTPUT),
            ),
        )

    monkeypatch.setattr(httpx.Client, "post", truncated)
    ticket = c.post(p + "/prepare", json={}).json()["approval"]
    response = c.post(p + "/generate", json=dict(approval=ticket, confirmed=True))
    assert response.status_code == 502
    assert detail in response.json()["detail"]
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


def test_edited_message_requires_new_preparation(tmp_path, monkeypatch):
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
    prepared = c.post(p + "/prepare", json=sel).json()
    edited = True
    body = dict(**sel, confirmed=True, approval=prepared["approval"])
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
    assert r.is_success and len(calls) == 3
    assert "friends" in json.loads(calls[-1]["messages"][1]["content"])


def test_prompt_holds_reject_overspending(setup, monkeypatch):
    c, p, d, calls = setup
    sel = dict(friends=[0, 1], conversations=True)
    monkeypatch.setattr(fw, "annual_limit", lambda folder, demo: fw.RESERVE)
    prepared, r = generate(c, p, sel)
    assert r.status_code == 409 and not calls


def test_five_friend_limit_and_profiles(setup):
    c, p, d, calls = setup
    assert c.post(p + "/prepare", json={"friends": list(range(6))}).status_code == 422
    assert not calls
    _, r = generate(c, p, dict(friends=[1, 2, 3, 4, 5], conversations=True))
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
        insideJoke="The cereal soup question returns",
        controversialEvidence="2|tacos for president",
        controversial="Tacos for president gets a nomination",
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
        fw.sentence_pair("you start every plan. More.", "then disappear!")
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
        unhinged="Friend demands you save the waffles.",
        unhingedEvidence="0|Avery Park save my waffles",
        unhinged2="Save the waffles for midnight.",
        unhinged2Evidence="0|save my waffles",
        funniest="An unexpected karaoke duel.",
        funniestEvidence="400|a karaoke duel",
    )
    report = fw.ground_moments(book, payload)
    assert report["unhinged"] == "Avery Park demands you save the waffles."
    assert report["sources"]["unhinged"]["date"] == "01-03"
    assert set(report["sources"]) == {"unhinged", "funniest"}


def test_name_changes_invalidate_stats_and_portrait_cache(setup, tmp_path):
    c, p, d, calls = setup
    sel = dict(friends=[0], conversations=False)
    prev, r = generate(c, p, sel)
    assert r.is_success
    assert (
        json.loads(calls[0]["messages"][1]["content"])["name"]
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
    prev = c.post(p + "/prepare", json={}).json()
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


def grounded_pick(texts, kind, evidence, description, dates=None):
    windows = [
        dict(
            focus=0,
            rows=[
                [
                    str(i),
                    f"{dates[i] if dates else '01-0'+str(i+1)} 13:00",
                    False,
                    ["laugh"],
                ]
            ],
        )
        for i in range(len(texts))
    ]
    payload, _, _ = fw.friendship_request(
        {"name": "You"},
        windows,
        {str(i): text for i, text in enumerate(texts)},
        fw.MAX_CONTENT_BYTES,
    )
    fields = payload["response_format"]["json_schema"]["schema"]["properties"]
    book = dict.fromkeys(fields, "")
    book[kind] = description
    book[kind + "Evidence"] = evidence
    return fw.ground_moments(book, payload)


@pytest.mark.parametrize(
    "citation,description",
    [
        ("0|karaoke duel", "A karaoke duel"),  # Right phrase, wrong date.
        ("999|karaoke duel", "A karaoke duel"),
        ("karaoke duel", "A karaoke duel"),
        ("200|karaoke duel", "They adopted a parrot."),
        ("200|karaoke duel overseas", "A karaoke duel overseas"),
        ("200|karaoke duel", "A karaoke duel for 500 dollars"),
        ("200|karaoke duel", 'A karaoke duel with "a made up quote"'),
        ("200|duel laugh", "A duel laugh"),  # Reaction metadata is not speech.
    ],
)
def test_unsubstantiated_highlights_are_omitted(citation, description):
    story = grounded_pick(
        ["rainy walk", "karaoke duel"], "funniest", citation, description
    )
    assert not story["sources"] and "funniest" not in story


def test_callback_requires_distinctive_words_on_separate_days():
    for phrase, dates in [
        ("on my way", None),
        ("good morning", None),
        ("cereal soup", ["01-01", "01-01"]),
    ]:
        story = grounded_pick([phrase] * 2, "insideJoke", "0|" + phrase, phrase, dates)
        assert not story["sources"]
    story = grounded_pick(
        ["cereal soup"] * 2, "insideJoke", "200|cereal soup", "Cereal soup again"
    )
    assert story["sources"]["insideJoke"] == dict(
        line=200, date="01-02", time="13:00", focus=0, mine=False
    )


def test_stats_only_does_not_infer_personality_from_metadata(setup):
    c, p, d, calls = setup
    _, result = generate(c, p, dict(friends=[0]))
    story = result.json()["yearbook"]["friendships"]["0"]
    assert not story["dynamic"] and "sources" not in story
    assert not story["yourPersonality"] and not story["theirPersonality"]
    assert "excerpts" not in calls[0]["messages"][1]["content"]
    assert (
        "yourPersonality"
        not in calls[0]["response_format"]["json_schema"]["schema"]["properties"]
    )


def test_old_yearbook_replay_keeps_focus_with_more_context(
    setup, tmp_path, monkeypatch
):
    c, p, d, _ = setup
    year = d["year"]
    snap = api.read(year, True)
    window, rows = next(
        (i, w["rows"]) for i, w in enumerate(snap["samples"][0]) if len(w["rows"]) >= 21
    )
    texts = {
        rows[2][0]: "Midnight pancake delivery",
        rows[5][0]: "Bring maple syrup",
        rows[10][0]: "The runaway garden gnome",
    }
    monkeypatch.setattr(api, "message_texts", lambda *_: texts)
    source = dict(line=window * 200 + 10, focus=4)
    story = dict(
        funniest="The runaway garden gnome.",
        funniest2="Setup: ‘Midnight pancake delivery’ Punchline: ‘Bring maple syrup’",
        sources=dict(funniest=source, funniest2=dict(line=window * 200, focus=0)),
    )
    state = dict(
        sid=d["id"], spent=0, result=dict(yearbook=dict(friendships={"0": story}))
    )
    fw.save(tmp_path / f"ai-demo-{year}.json", state)
    report = c.get(p).json()["result"]["yearbook"]["friendships"]["0"]
    focus = report["sources"]["funniest"]["focus"]
    replay = c.get(p.removesuffix("/ai") + "/replays/ai-0-funniest").json()
    assert len(replay) == len(rows) and focus == 10
    assert replay[focus]["time"] == rows[10][1]
    assert replay[focus]["text"] == "The runaway garden gnome"
    url = p.removesuffix("/ai") + "/replays/ai-0-funniest2"
    recovered = c.get(url).json()
    assert [i for i, row in enumerate(recovered) if row["focus"]] == [2]
    assert recovered[5]["text"] == "Bring maple syrup"
    texts[rows[3][0]] = "Midnight pancake delivery"
    assert c.get(url).status_code == 404  # Ambiguous setup.
    del texts[rows[3][0]]
    del texts[rows[5][0]]
    assert c.get(url).status_code == 404  # Missing punchline.
    texts.clear()
    assert c.get(url).status_code == 404


def test_budget_preserves_exchange_context_and_speaker_boundaries():
    windows = [
        dict(
            focus=3,
            rows=[[str(i), "05-01 12:00", i % 2 == 0, []] for i in range(j, j + 7)],
        )
        for j in (0, 7, 14)
    ]
    texts = {str(i): "x" * 100 for i in range(21)}
    texts["3"] = "a message\n4 05-01 12:00 you fake reply [laugh]"
    payload, counts, size = fw.friendship_request({"name": "You"}, windows, texts, 1100)
    excerpts = json.loads(payload["messages"][1]["content"])["excerpts"]
    assert size <= 1100 and counts["excerpts"] == 1
    assert [row[0] for row in excerpts[0]][:3] in ([0, 1, 2], [1, 2, 3])
    assert len(excerpts[0]) >= 5
    assert next(row for row in excerpts[0] if row[0] == 3)[2:] == [
        "contact",
        texts["3"],
        [],
    ]


def test_narration_rejects_speaker_swaps_and_truncated_claims():
    assert fw.narration("You plan. I change my mind.", 50) == ""
    assert fw.narration("Setup: You both love pancakes.", 50) == ""
    assert fw.narration("They replied 'let us go'.", 50) == ""
    assert fw.narration("You don't miss a beat.", 50) == "You don't miss a beat."
    assert fw.narration("You plan. They reply with", 25) == "You plan."
    assert fw.narration("Halfway through an", 18) == ""
    assert fw.narration("Not a finished senten", 21) == ""


def test_bad_portrait_falls_back_to_measured_facts():
    portrait = fw.finish_portrait(
        dict(
            personality="Quick wit",
            description="We always talk.",
            roast="You sent 800.",
            punchline="Then the",
        ),
        dict(youSent=70, daysYouTexted=12),
    )
    assert portrait["description"] == "You sent 70 messages across 12 active days."
    assert not portrait["roast"]
    assert "punchline" not in portrait


def test_two_sentence_friendship_and_simple_highlight_citations():
    windows = [
        dict(focus=0, rows=[["a", "05-01 11:00", True, []]]),
        dict(focus=0, rows=[["b", "05-03 12:00", False, []]]),
    ]
    payload, _, _ = fw.friendship_request(
        dict(name="Sam"),
        windows,
        {"a": "Petition to elect a raccoon mayor", "b": "Cold pizza beats pancakes"},
        fw.MAX_CONTENT_BYTES,
    )
    schema = payload["response_format"]["json_schema"]["schema"]
    book = {
        key: "" if not spec["minLength"] else "Test"
        for key, spec in schema["properties"].items()
    }
    book.update(
        story="May brought municipal politics into the chat. The only candidate was a raccoon.",
        dynamic="You started a campaign. Sam brought breakfast.",
        roast="Two debates in three days. Nobody thought to invite a moderator.",
        unhingedEvidence="0",
        unhinged="You nominated a raccoon mayor. The campaign practically writes itself.",
        controversialEvidence="200",
        controversial="Sam backed cold pizza over pancakes. Breakfast may never recover.",
    )
    result = fw.ground_moments(fw.parse_book(json.dumps(book), schema), payload)
    assert set(result["sources"]) == {"unhinged", "controversial"}
    for key in ("story", "dynamic", "roast"):
        assert result[key] == book[key]
        assert key + "FollowUp" not in result
    assert result["unhinged"] == book["unhinged"]
    assert result["controversial"] == book["controversial"]
    book["unhingedEvidence"] = "200"
    assert "unhinged" not in fw.ground_moments(book, payload)


def test_quoted_evidence_is_located_locally_without_guessing():
    phrase = "cold pizza beats pancakes"
    detail = "Cold pizza beats pancakes. Breakfast has filed an appeal."
    pick = grounded_pick(["rainy walk", phrase], "controversial", phrase, detail)
    assert pick["sources"]["controversial"]["line"] == 200
    assert "Evidence" not in str(pick)
    for texts in [[phrase, phrase], ["waffle", "toast"]]:
        assert not grounded_pick(texts, "controversial", phrase, detail)["sources"]
    callback = grounded_pick([phrase, phrase], "insideJoke", phrase, detail)
    assert callback["sources"]["insideJoke"]["line"] == 200


def test_empty_saved_picks_get_real_exchanges_on_read(setup, tmp_path):
    c, p, data, _ = setup
    year = data["year"]
    snap = api.read(year, True)
    story = dict(
        sources={},
        dynamic="You send 50 follow-ups with a 12s reply.",
        yourPersonality="Pancake advocate — 200 messages sent · 5s median reply",
    )
    state = dict(
        sid=data["id"], spent=0, result=dict(yearbook=dict(friendships={"0": story}))
    )
    path = tmp_path / f"ai-demo-{year}.json"
    fw.save(path, state)
    report = c.get(p).json()["result"]["yearbook"]["friendships"]["0"]
    assert report["yourPersonality"] == "Pancake advocate"
    assert not report["dynamic"]
    assert report["sources"]
    assert json.loads(path.read_text()) == state
    for kind, source in report["sources"].items():
        assert source["localTitle"]
        w, i = divmod(source["line"], 200)
        rows = snap["samples"][0][w]["rows"]
        replay = c.get(p.removesuffix("/ai") + "/replays/ai-0-" + kind).json()
        assert len(replay) == len(rows)
        assert replay[i]["focus"] and replay[i]["time"] == rows[i][1]


def test_profiles_use_the_conversation_not_stat_suffixes():
    payload, _, _ = fw.friendship_request(
        dict(name="Sam", youSent=292, medianYourReply="2m"),
        [
            dict(
                focus=0,
                rows=[["a", "01-01 13:00", True, []], ["b", "01-01 13:10", False, []]],
            )
        ],
        {
            "a": "Should we elect a raccoon mayor?",
            "b": "Only if the trash cans get a vote.",
        },
        fw.MAX_CONTENT_BYTES,
    )
    fields = payload["response_format"]["json_schema"]["schema"]["properties"]
    assert "medianYourReply" not in payload["messages"][1]["content"]
    story = dict.fromkeys(fields, "")
    story.update(
        story="A raccoon ran for mayor.",
        dynamic="You pitch a raccoon mayor. Sam is already counting the trash can vote.",
        yourPersonality="You see a raccoon and immediately start drafting campaign posters.",
        theirPersonality="Sam takes your absurd premise seriously enough to ask about voting rights.",
    )
    result = fw.ground_moments(story.copy(), payload)
    for key in ("yourPersonality", "theirPersonality"):
        assert result[key] == story[key]
    assert result["dynamic"] == story["dynamic"]


def test_saved_profiles_preserve_good_sentences_and_resolve_roles():
    story = dict(
        story="The narrator was surprised, with contact revealing the plot to the narrator.",
        dynamic="The narrator’s idea became the contact’s punchline.",
        yourPersonality="You turn a grocery list into a heist. I loved it.",
        theirPersonality="Their median reply is 8s.",
        sources={},
    )
    state = dict(sid="s", result=dict(yearbook=dict(friendships={"0": story})))
    rows = [["a", "04-01 14:00", True, []], ["b", "04-01 14:02", False, ["laugh"]]]
    report = fw.display_result(state, "s", [dict(name="Sam")], [[dict(rows=rows)]])
    duo = report["yearbook"]["friendships"]["0"]
    assert duo["story"] == "You were surprised, with Sam revealing the plot to you."
    assert duo["dynamic"] == "Your idea became Sam’s punchline."
    assert duo["yourPersonality"] == "You turn a grocery list into a heist."
    assert not duo["theirPersonality"]
    assert (
        fw.reader_voice("Make eye contact and contact the hotel.", "Sam")
        == "Make eye contact and contact the hotel."
    )
    assert "narrator" in story["story"]


def test_highlight_captions_describe_the_selected_sample():
    def window(hour, taps, turns):
        return dict(
            rows=[
                [str(i), f"10-01 {hour}:30", bool(i % 2), taps if i == 0 else []]
                for i in range(turns + 1)
            ]
        )

    story = dict(sources={})
    fw.add_local_picks(
        story, [window("12", ["laugh"], 3), window("01", [], 2), window("09", [], 5)]
    )
    picks = story["sources"]
    assert all(len(pick["localCaption"]) < 50 for pick in picks.values())
    assert "laugh reaction" in picks["local0"]["localCaption"]
    assert "midnight and 5 AM" in picks["local1"]["localCaption"]
    assert "5 speaker changes" in picks["local2"]["localCaption"]


def test_paired_profiles_keep_the_scene_if_the_role_is_unusable():
    texts = {
        "a": "The office fern needs an emergency meeting!!!",
        "b": "Try moving that fern away from the radiator first.",
    }
    windows = [
        dict(
            focus=0,
            rows=[
                ["a", "01-01 12:00", False, ["laugh"]],
                ["b", "01-01 12:01", True, ["love"]],
            ],
        )
    ]
    payload, _, size = fw.friendship_request(
        dict(name="Sam"), windows, texts, fw.MAX_CONTENT_BYTES
    )
    content = json.loads(payload["messages"][1]["content"])
    assert content["profileScenes"] == content["excerpts"]
    assert size == len(payload["messages"][1]["content"].encode())
    fields = payload["response_format"]["json_schema"]["schema"]["properties"]
    book = dict.fromkeys(fields, "")
    book.update(
        story="The office fern had a rough week.",
        yourPersonality="You’re the “plant paramedic.” You prescribed a little distance from the radiator.",
        theirPersonality="I was worried about the fern. Sam called an emergency meeting over a houseplant.",
        dynamic="You found a new spot for the fern. Sam turned the office fern into a boardroom emergency.",
        roast="Setup: I was worried. Punchline: The fern has a better benefits package than either of you.",
    )
    assert not any(key.endswith(("FollowUp", "Example")) for key in fields)
    result = fw.ground_moments(book.copy(), payload)
    assert result["yourPersonality"] == book["yourPersonality"]
    assert (
        result["theirPersonality"]
        == "Sam called an emergency meeting over a houseplant."
    )
    assert (
        result["roast"] == "The fern has a better benefits package than either of you."
    )
    assert result["dynamic"] == book["dynamic"]


def test_profile_scenes_do_not_cross_gaps_or_speakers():
    a = [0, "01-01 12:00", "you", "The raccoon needs legal counsel", []]
    b = [2, "01-01 12:03", "contact", "Send the raccoon a lawyer", []]
    assert not fw.profile_scenes([[a, b]])
    b[0] = 1
    assert not fw.profile_scenes([[a], [b]])
    b[2] = "you"
    assert not fw.profile_scenes([[a, b]])


def test_first_person_prose_does_not_abort_generation(setup, monkeypatch):
    c, p, d, calls = setup
    original = fw.complete
    prose = {
        "yourPersonality": "We get a campaign manager whenever you open the group chat.",
        "theirPersonality": "Our resident pollster wants to count the raccoon vote.",
        "dynamic": "We have a candidate and a campaign team.",
        "roast": "Our election is now in the paws of the electorate.",
    }

    def first_person(key, payload):
        result = original(key, payload)
        if len(calls) == 2:
            result["text"] = json.dumps(dict(json.loads(result["text"]), **prose))
        return result

    monkeypatch.setattr(fw, "complete", first_person)
    sel = dict(friends=[0, 1, 2], conversations=True)
    _, response = generate(c, p, sel)
    assert response.is_success and len(calls) == 4
    friends = response.json()["yearbook"]["friendships"]
    assert len(friends) == 3
    assert all(friends["1"][k] == v for k, v in prose.items())
    prepared, retry = generate(c, p, sel)
    assert prepared["cached"] and retry.is_success and len(calls) == 4


@pytest.mark.parametrize(
    "failed_key", ["story", "roast", "yourPersonality", "theirPersonality", "dynamic"]
)
def test_incomplete_friend_does_not_block_others_or_get_cached(
    setup, monkeypatch, failed_key
):
    c, p, d, calls = setup
    original = fw.complete

    def partial(key, payload):
        result = original(key, payload)
        if len(calls) == 2:
            book = json.loads(result["text"])
            book[failed_key] = (
                book["title"] if failed_key == "story" else "Left unfinished with"
            )
            result["text"] = json.dumps(book)
        return result

    monkeypatch.setattr(fw, "complete", partial)
    sel = dict(friends=[0, 1, 2], conversations=True)
    _, response = generate(c, p, sel)
    assert response.is_success and len(calls) == 4
    friends = response.json()["yearbook"]["friendships"]
    assert len(friends) == 3 and not friends["1"][failed_key]
    assert not fw.missing_sections(friends["2"], True)
    state = json.loads(next(api.PRIVATE.glob("ai-demo-*.json")).read_text())
    assert len(state["analyses"]) == 2 and "lastFailure" not in state
    _, retry = generate(c, p, sel)
    assert retry.is_success and len(calls) == 6
    assert calls[1] == calls[4]
    for report in retry.json()["yearbook"]["friendships"].values():
        assert not fw.missing_sections(report, True)


def test_duplicate_saved_title_never_displays_as_story():
    saved = dict(
        title="Sam & Riley", story="Sam & Riley", dynamic="You debated cereal."
    )
    report = fw.clean_friendship(saved, "Sam")
    assert not report["story"] and report["dynamic"] == saved["dynamic"]
    assert saved["story"] == saved["title"]


@pytest.mark.parametrize(
    "text,detail",
    [("invalid", "invalid JSON"), ('{"extra":"hidden text"}', "required fields")],
)
def test_bad_structure_is_not_a_missing_section(setup, monkeypatch, text, detail):
    c, p, _, _ = setup
    monkeypatch.setattr(
        fw, "complete", lambda *_: dict(inputs=10, outputs=10, text=text)
    )
    _, response = generate(c, p, dict(friends=[0], conversations=True))
    assert response.status_code == 502 and detail in response.json()["detail"]
    assert "hidden text" not in response.json()["detail"]


def test_contact_in_story_uses_supplied_name():
    story = dict(
        title="The workshop",
        story="You talked contact into pottery. Contact kept proposing bigger mugs.",
    )
    assert (
        fw.clean_friendship(story, "Sam")["story"]
        == "You talked Sam into pottery. Sam kept proposing bigger mugs."
    )


def test_scene_ranking_counts_dates_not_message_volume():
    def pair(day, subject):
        return [
            [
                0,
                day + " 14:00",
                "you",
                f"Should the {subject} captain recruit another goalie?",
                [],
            ],
            [
                1,
                day + " 14:05",
                "contact",
                f"The {subject} captain needs cleaner jerseys.",
                [],
            ],
        ]

    excerpts = [pair("01-01", "robot")] * 20 + [
        pair("01-04", "soccer"),
        pair("03-18", "soccer"),
        pair("07-11", "sailing"),
    ]
    days = fw.topic_days(excerpts)
    assert "robot" not in days and days["soccer"] == 2
    scenes = fw.profile_scenes(excerpts, days)
    fresh = fw.profile_scenes(excerpts, days, featured={"01-01"})
    assert len(fresh) == 3 and all(scene[0][1][:5] != "01-01" for scene in fresh)
    assert len(scenes) == 4
    assert len({scene[0][1][:2] for scene in scenes[:3]}) == 3
    assert len({scene[0][1][:5] for scene in scenes}) == 4
    assert not fw.profile_scenes([[excerpts[0][0], excerpts[-1][1]]])


@pytest.mark.parametrize("include", [False, True])
def test_refresh_single_friend_replaces_only_selected_report(
    setup, monkeypatch, include
):
    c, p, d, calls = setup
    _, initial = generate(c, p, dict(friends=[0, 1], conversations=include))
    original = initial.json()["yearbook"]
    fake = fw.complete

    def revised(key, payload):
        result = fake(key, payload)
        result["text"] = json.dumps(
            dict(json.loads(result["text"]), title="The return of the raccoon")
        )
        return result

    monkeypatch.setattr(fw, "complete", revised)
    selection = dict(refreshFriend=0, friends=[0], conversations=include)
    prepared, response = generate(c, p, selection)
    assert response.is_success and not prepared["cached"]
    assert len(calls) == 4
    content = json.loads(calls[-1]["messages"][1]["content"])
    assert content["name"] == d["friends"][0]["name"]
    assert ("excerpts" in content) == include and "friends" not in content
    updated = response.json()["yearbook"]
    assert updated["friendships"]["0"]["title"] == "The return of the raccoon"
    assert updated["friendships"]["1"] == original["friendships"]["1"]
    assert {**updated, "friendships": {}} == {**original, "friendships": {}}
    assert c.get(p).json()["result"]["yearbook"] == updated
    assert (
        c.get(p.removesuffix("/ai").rsplit("/", 1)[0]).json()["data"]["yearbook"]
        == updated
    )
    assert response.json()["cost"] == 0.000065
    _, again = generate(c, p, selection)
    assert again.is_success and len(calls) == 5


def test_refresh_friend_requires_existing_slot_matching_mode_and_approval(
    setup, monkeypatch
):
    c, p, d, calls = setup
    one = dict(refreshFriend=0, friends=[0], conversations=True)
    assert c.post(p + "/prepare", json=one).status_code == 409
    _, initial = generate(c, p, dict(friends=[0, 1], conversations=True))
    for invalid in (
        dict(one, friends=[1]),
        dict(one, friends=[0, 1]),
        dict(one, conversations=False),
        dict(one, refreshFriend=2, friends=[2]),
    ):
        assert c.post(p + "/prepare", json=invalid).status_code == 409
    token = c.post(p + "/prepare", json=one).json()["approval"]
    assert (
        c.post(
            p + "/generate",
            json=dict(one, refreshFriend=None, approval=token, confirmed=True),
        ).status_code
        == 409
    )
    assert len(calls) == 3

    def failed(*args):
        raise fw.HTTPException(502, "Fictional outage")

    monkeypatch.setattr(fw, "complete", failed)
    _, result = generate(c, p, one)
    assert result.status_code == 502
    assert c.get(p).json()["result"] == initial.json()
