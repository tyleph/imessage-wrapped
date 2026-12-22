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
    assert all(c[2] != "Left on read" for c in clips)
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
            if clip["kind"] in ("Reaction frenzy", "Emoji overload"):
                assert 0 <= clip["focus"] < len(rows)
                assert len({r[3] for r in rows}) == 2
                continue
            assert 0 <= clip["focus"] < len(rows) <= 9
            assert all(row[0] not in seen for row in rows)
            seen.update(row[0] for row in rows)


def test_first_reply_excludes_live_back_and_forth():
    from backend.app.analytics import first_replies, ME

    rows = chat([0, 21600, 21658, 21662, 21663, 21664, 50000, 80000, 110000])
    for i in [0, 3, 5, 7]:
        rows[i].who = ME
    assert list(first_replies(rows)) == [62, 30000]
    assert (
        personality([], [59] * 5 + [60] * 5, 0, 0, {})[0]["name"] == "Rapid responder"
    )
    assert not personality([], [59] * 4 + [60] * 6, 0, 0, {})
    assert not personality([], [5] * 9, 0, 0, {})


def test_night_boundaries_and_weighted_windows():
    from backend.app.analytics import peak_periods
    from datetime import datetime

    midnight = datetime(2026, 4, 2).timestamp()
    rows = chat([midnight + x for x in [-1, 0, 1, 2, 600, 17999, 18000, 18001]])
    rows[-1].text = "😂😂😂"
    results = {
        k: (count, [m.guid for m in window])
        for k, count, _, window, _ in peak_periods(
            rows, {"0": ["love"] * 2, "1": ["like"]}
        )
    }
    assert results["After midnight"] == (3, ["1", "2", "3"])
    assert results["Reaction frenzy"][0] == 3
    assert results["Emoji overload"][0] == 3
    assert not list(peak_periods(rows[-1:], {}))


def test_reel_reserves_first_slots_for_records():
    data = build(2026, sample(2026))["data"]
    assert [m["kind"] for m in data["moments"][:3]] == [
        "After midnight",
        "Reaction frenzy",
        "Emoji overload",
    ]
    assert all(
        m["kind"] not in ("Back from the dead", "Left on read") for m in data["moments"]
    )


def test_dm_records_replace_comedy_club():
    source = sample(2026)
    dm = next(iter(source[3].values()))
    for m in dm:
        source[5][m.guid] = ["laugh"]
        m.text += " 😂"
    data = build(2026, source)["data"]
    kinds = {h["kind"] for friend in data["friends"] for h in friend["moments"]}
    assert {"Reaction frenzy", "Emoji overload"} <= kinds
    assert "Comedy club" not in kinds
    assert any(
        h["kind"] == "Comedy club" for group in data["groups"] for h in group["moments"]
    )
