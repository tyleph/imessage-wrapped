from .importers import ME
from collections import Counter, defaultdict
from statistics import median
import re


def burst(ms, minutes):
    left = 0
    best = (0, None)
    for i, m in enumerate(ms):
        while m.t - ms[left].t >= minutes * 60:
            left += 1
        if i - left + 1 > best[0]:
            best = i - left + 1, ms[left]
    return best


def streak(ms):
    days = sorted({m.dt.toordinal() for m in ms})
    best = run = 0
    prev = -1
    for day in days:
        run = run + 1 if day == prev + 1 else 1
        best = max(best, run)
        prev = day
    return best


def stats(ms):
    starts, ghosted, doubles = Counter(), Counter(), Counter()
    replies = defaultdict(list)
    for a, b in zip(ms, ms[1:]):
        gap = b.t - a.t
        if gap >= 21600:
            if "?" in a.text or "？" in a.text:
                ghosted[a.who] += 1
            starts[b.who] += 1
        elif a.who != b.who:
            replies[b.who].append(gap)
        else:
            doubles[b.who] += 1
    return starts, ghosted, doubles, replies


def duration(n):
    if n >= 86400:
        return f"{n/86400:.1f}d"
    if n >= 3600:
        return f"{n/3600:.1f}h"
    if n >= 60:
        return f"{n/60:.1f}m"
    return f"{n:.0f}s"


def delay(nums):
    return duration(median(nums)) if nums else "—"


def moment(ms):
    options = []
    for minutes in (5, 10, 30, 60):
        n, m = burst(ms, minutes)
        options.append((n / minutes, n, minutes, m))
    rate, n, minutes, m = max(options)
    start = next(i for i, x in enumerate(ms) if x is m)
    return rate, minutes, ms[start : start + n]


EMOJI = re.compile(
    r"(?:[🇦-🇿]{2}|[\U0001f300-\U0001faff\u2600-\u27bf]\ufe0f?[🏻-🏿]?(?:\u200d[\U0001f300-\U0001faff\u2600-\u27bf]\ufe0f?[🏻-🏿]?)*)"
)


def personality(mine, quick, doubles, late, direct):
    """Saturating style meters. Require evidence before naming a trait."""
    traits = []

    def trait(name, hits, total, benchmark, description):
        if total >= 10 and hits:
            traits.append(
                dict(
                    name=name,
                    score=round(100 * hits / (hits + benchmark * total)),
                    reason=f"{hits:,} of {total:,} {description}",
                )
            )

    trait(
        "Rapid responder",
        sum(x < 60 for x in quick),
        len(quick),
        0.5,
        "DM replies took under a minute",
    )
    trait("Night owl", late, len(mine), 0.2, "sent between midnight and 5 AM")
    trait(
        "Serial texter", doubles, len(mine), 0.33, "sent before anyone else jumped in"
    )
    trait(
        "Novelist",
        sum(len(m.text.split()) >= 30 for m in mine),
        len(mine),
        0.1,
        "texts had at least 30 words",
    )
    trait(
        "Emoji enthusiast",
        sum(bool(EMOJI.search(m.text)) for m in mine),
        len(mine),
        0.25,
        "texts featured emoji",
    )
    starts = Counter()
    for chat in direct.values():
        starts.update(stats(chat)[0])
    trait("First move", starts[ME], sum(starts.values()), 0.5, "DM restarts were yours")
    return sorted(traits, key=lambda t: -t["score"])


def behavior(rows, rx, group):
    """Return per-speaker evidence and a ranked, diverse set of replay windows."""
    from bisect import bisect_right
    from math import log2

    times = [m.t for m in rows]
    events = []
    evidence = defaultdict(Counter)
    gaps = defaultdict(list)
    for a, b in zip(rows, rows[1:]):
        gaps[a.dt.hour // 4].append(b.t - a.t)
    baseline = {k: median(v) for k, v in gaps.items() if len(v) >= 10}
    for i, m in enumerate(rows):
        seen = evidence[m.who]
        seen["Night owl"] += int(m.dt.hour < 5)
        seen["Reporter"] += int(bool(re.search(r"https?://", m.text)))
        seen["Planner"] += int(
            bool(
                re.search(
                    r"\b(what time|meet at|free (on|at)|reservation|who.s (down|coming)|plans for)\b",
                    m.text,
                    re.I,
                )
            )
        )
        if not m.text:
            continue
        before = m.t - times[i - 1] if i else 0
        after = times[i + 1] - m.t if i + 1 < len(rows) else 0
        stop = bisect_right(times, m.t + 600, i + 1)
        following = rows[i + 1 : stop]
        others = {b.who for b in following} - {m.who}
        r = rx.get(m.guid, [])
        laughs = r.count("laugh")
        neg = r.count("question") + r.count("dislike")

        def candidate(kind, strength, reason):
            events.append((strength, i, kind, reason))

        if laughs:
            seen["Jester"] += 1
            candidate(
                "Comedy club", 65 + 10 * log2(laughs), f"{laughs} laugh reactions"
            )
        if len(r) >= 2:
            candidate("Crowd favorite", 45 + 6 * log2(len(r)), f"{len(r)} reactions")
        if before >= 21600 and others:
            seen["Starter"] += 1
            if len(others) >= 2:
                seen["Leader"] += 1
            if before >= 86400:
                seen["Necromancer"] += 1
                candidate(
                    "Back from the dead",
                    55 + 6 * log2(before / 86400),
                    f"{duration(before)} of silence, then {len(following)} follow-ups in 10 min",
                )
        if neg and len(others) >= 2:
            seen["Instigator"] += 1
            candidate(
                "Possible debate",
                60 + 4 * neg + 3 * len(others) + log2(stop - i),
                f"{neg} 👎 or ❓ · {len(others)} others joined in 10 min",
            )
        if (
            len(following) >= 15
            and len(others) >= (2 if group else 1)
            and before >= 600
        ):
            candidate(
                "Group chat detonation" if group else "Off to the races",
                45 + 4 * log2(len(following)),
                f"{len(following)} follow-ups in 10 min",
            )
        if m.dt.hour < 5 and others and len(following) >= 8:
            candidate(
                "Sleep is optional",
                35 + 4 * log2(len(following)),
                f"{len(following)} more texts in 10 min",
            )
        if (
            group
            and after >= max(3600, 10 * baseline.get(m.dt.hour // 4, 0))
            and i >= 6
            and m.t - times[i - 6] <= 300
        ):
            if len({a.who for a in rows[i - 6 : i + 1]}) >= 3 and not re.search(
                r"\b(bye|gn|good ?night|ttyl)\b", m.text, re.I
            ):
                seen["Chat killer"] += 1
                candidate(
                    "Left on read",
                    64 + 4 * log2(after / 3600),
                    f"7 texts in 5 min, then {duration(after)} of silence",
                )
    # Keep the focal message and up to four nearby messages on either side.
    chosen = []
    occupied = set()
    kinds = Counter()
    for score, i, kind, reason in sorted(events, key=lambda x: -x[0]):
        if kinds[kind] >= 2:
            continue
        lo = hi = i
        while lo > max(0, i - 4) and times[lo] - times[lo - 1] < 21600:
            lo -= 1
        while hi < min(len(rows) - 1, i + 4) and times[hi + 1] - times[hi] < 21600:
            hi += 1
        span = set(range(lo, hi + 1))
        if occupied.intersection(span):
            continue
        occupied.update(span)
        kinds[kind] += 1
        chosen.append((score, i - lo, kind, reason, rows[lo : hi + 1]))
        if len(chosen) == 7:
            break
    return evidence, chosen


ROLE_UNITS = {
    "Jester": "texts earning laughs",
    "Night owl": "overnight texts",
    "Reporter": "links shared",
    "Planner": "planning cues",
    "Starter": "starts with a response",
    "Leader": "starts drawing multiple people",
    "Necromancer": "day-long silences revived",
    "Instigator": "possible debates",
    "Chat killer": "abrupt silences",
}


def role_scores(total, evidence):
    """Shrink rates toward the group mean with 40 messages of prior weight."""
    result = defaultdict(list)
    for role, unit in ROLE_UNITS.items():
        mean = sum(evidence[w][role] for w in total) / sum(total.values())
        if not mean:
            continue
        for w, n in total.items():
            hits = evidence[w][role]
            if n < 10 or hits < 2:
                continue
            rate = (hits + 40 * mean) / (n + 40)
            score = round(100 * rate / (rate + mean))
            if score >= 50:
                result[w].append(
                    dict(name=role, score=score, reason=f"{hits:,} {unit}")
                )
    for traits in result.values():
        traits.sort(key=lambda t: -t["score"])
    return result
