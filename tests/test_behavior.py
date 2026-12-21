from collections import Counter, defaultdict
from backend.app.analytics import behavior, role_scores, personality
from backend.app.importers import Msg
from backend.app.models import build
from fixtures.demo import sample


def chat(times):
    return [Msg(t, str(i % 3), "example", str(i)) for i, t in enumerate(times)]


def test_chat_killer_requires_burst_and_observed_silence():
    v = chat([0, 10, 20, 30, 40, 50, 60, 5500])
    evidence, clips = behavior(v, {}, True)
    assert evidence["0"]["Chat killer"] == 1
    assert clips[0][4][clips[0][1]].guid == "6"
    assert not behavior(v[:-1], {}, True)[0]["0"]["Chat killer"]
    v[6].text = "goodnight"
    assert not behavior(v, {}, True)[0]["0"]["Chat killer"]


def test_group_sample_size_and_debate():
    v = chat([0, 86401, 86402, 86403])
    e, clips = behavior(v, {"1": ["question"]}, True)
    assert all(
        e["1"][x] == 1 for x in ["Starter", "Leader", "Necromancer", "Instigator"]
    )
    assert len(clips) == 1 and clips[0][2] == "Possible debate"
    assert clips[0][4][0].guid == "1"
    hits = defaultdict(Counter)
    hits["tiny"]["Jester"] = 1
    hits["active"]["Jester"] = 20
    scores = role_scores(Counter(tiny=1, active=100, other=100), hits)
    assert not scores["tiny"] and scores["active"][0]["score"] > 50


def test_reel():
    result = build(2026, sample(2026))
    data = result["data"]
    assert 0 < len(data["moments"]) <= 10
    assert data["traits"][0]["name"] == data["title"]
    assert not personality([], [], 0, 0, {})
    for chat_data in data["friends"] + data["groups"]:
        seen = set()
        for clip in chat_data["moments"]:
            rows = result["refs"][clip["id"]]
            assert 0 <= clip["focus"] < len(rows) <= 9
            assert all(row[0] not in seen for row in rows)
            seen.update(row[0] for row in rows)
