from .importers import ME
from collections import Counter, defaultdict
from statistics import median
import re

# Keep connecting words inside phrases ("hot or cold"), never rank them alone.
_FILLER = set("""
a an the and or but if so then than as at by for from in of on to with about
into out up down over under after before through between during because when
while until though also just very really too only even still like well actually
basically literally maybe that this these those there here it its it's that's
i i'm im i've i'll i'd me my mine we we're we've we'll we'd us our ours
you u ur you're youre you've you'll you'd your yours he him his he's she her
hers she's they them their theirs they're they've all any some more most much
what what's who which where why how is am are was were be been being have has
had do does did can could would should will may might must shall not no don't
dont didn't doesn't isn't aren't wasn't can't cant won't wouldn't gonna wanna
get got go going need want know think one something anything everything
""".split())
_LINK = re.compile(r"https?://\S+|www\.\S+|(?<!\S)\S*@\S+|\b[\w.-]+\.[a-z]{2,}\b\S*")
_WORDS = re.compile(r"[^\W\d_]+(?:'[^\W\d_]+)*(?:[ \t]+[^\W\d_]+(?:'[^\W\d_]+)*)*")


def top_vocabulary(mine):
    counts = Counter()
    first_day, repeated = {}, set()
    for m in mine:
        day = m.dt.date()
        text = _LINK.sub(".", m.text.casefold().replace("’", "'"))
        seen = set()
        for segment in _WORDS.findall(text):
            words = segment.split()
            content = [2 <= len(w) <= 24 and w not in _FILLER for w in words]
            for i, word in enumerate(words):
                if not content[i]:
                    continue
                seen.add(word)
                for j in (i + 1, i + 2):
                    if j < len(words) and content[j] and word != words[j]:
                        seen.add(" ".join(words[i : j + 1]))
            # Preserve short standalone expressions such as "on my way".
            if (
                2 <= len(words) <= 3
                and content[-1]
                and words[0] in {"on", "one", "no", "so", "my", "i", "we"}
                and max(map(len, words)) <= 24
            ):
                seen.add(" ".join(words))
        counts.update(seen)
        for term in seen:
            if first_day.setdefault(term, day) != day:
                repeated.add(term)

    # Collapse fragments when the longer expression explains most of their uses.
    hidden = set()
    for term in repeated:
        words = term.split()
        for size in range(1, len(words)):
            for i in range(len(words) - size + 1):
                part = " ".join(words[i : i + size])
                if counts[term] >= 0.7 * counts[part]:
                    hidden.add(part)
    ranked = sorted(repeated - hidden, key=lambda t: (-counts[t], t))
    return [(term, counts[term]) for term in ranked[:30]]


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

    fast = sum(x < 60 for x in quick)
    if fast * 2 >= len(quick):
        trait(
            "Rapid responder",
            fast,
            len(quick),
            0.5,
            "first replies after a DM restart took under a minute",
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
            if group:
                candidate(
                    "Comedy club", 65 + 10 * log2(laughs), f"{laughs} laugh reactions"
                )
        if group and len(r) >= 2:
            candidate("Crowd favorite", 45 + 6 * log2(len(r)), f"{len(r)} reactions")
        if before >= 21600 and others:
            seen["Starter"] += 1
            if len(others) >= 2:
                seen["Leader"] += 1
            if before >= 86400:
                seen["Necromancer"] += 1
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


def first_replies(rows):
    """Time from an incoming DM restart to the first response, even hours later."""
    pending = None
    for previous, m in zip(rows, rows[1:]):
        if m.who == ME:
            if pending is not None:
                yield m.t - pending
                pending = None
        elif m.t - previous.t >= 21600:
            pending = m.t


def peak_periods(rows, rx):
    """Best rolling ten-minute exchanges by activity, reactions and emoji."""
    weights = [
        (int(m.dt.hour < 5), len(rx.get(m.guid, ())), len(EMOJI.findall(m.text)))
        for m in rows
    ]
    for metric, (kind, unit) in enumerate(
        [
            ("After midnight", "texts"),
            ("Reaction frenzy", "reactions"),
            ("Emoji overload", "emoji"),
        ]
    ):
        left = score = best = 0
        speakers = Counter()
        for right, m in enumerate(rows):
            if metric == 0 and not weights[right][0]:
                left = right + 1
                speakers.clear()
                score = 0
                continue
            speakers[m.who] += 1
            score += weights[right][metric]
            while m.t - rows[left].t >= 600:
                author = rows[left].who
                speakers[author] -= 1
                if not speakers[author]:
                    del speakers[author]
                score -= weights[left][metric]
                left += 1
            if len(speakers) >= 2 and score > best:
                best = score
                start, end = left, right + 1
        if best >= 2:
            focal = max(range(start, end), key=lambda i: weights[i][metric])
            yield kind, best, unit, rows[start:end], focal - start


# Routine replies are weak evidence even when they recur on many days.
_ROUTINE = _FILLER | set("""
hey hi hello haha hahaha lol lmao omg yes yeah yep okay sure thanks thank
good morning night love miss way home work see soon later today tomorrow
right now sounds fine sorry time come coming going back here there please
call text let tell want need feel really much great nice happy birthday
""".split())


def distinctive_words(text):
    return _distinctive(re.findall(r"[^\W\d_]+", text.casefold()))


def _distinctive(words):
    return {w for w in words if len(w) >= 3 and w not in _ROUTINE}


def friendship_windows(rows, reactions):
    """Choose up to 2,000 texts in disjoint DM excerpts. Persist references only."""
    sessions = []
    for m in rows:
        if not m.guid or not m.text.strip():
            continue
        if not sessions or m.t - sessions[-1][-1].t >= 3600:
            sessions.append([])
        sessions[-1].append(m)

    def impact(m):
        taps = reactions.get(m.guid, [])
        return (
            5 * taps.count("laugh") + 2 * len(taps) + min(3, len(EMOJI.findall(m.text)))
        )

    candidates = []
    for session in sessions:
        for start in range(0, len(session), 200):
            chunk = session[start : start + 200]
            focus = max(
                range(len(chunk)),
                key=lambda i: (impact(chunk[i]), -abs(i - len(chunk) // 2)),
            )
            turns = sum(a.who != b.who for a, b in zip(chunk, chunk[1:]))
            late = sum(m.dt.hour < 5 for m in chunk)
            candidates.append((chunk, focus, turns, late, impact(chunk[focus])))

    # Count a phrase once per actual message date, even if several excerpts
    # came from the same day or a session ran past midnight.
    by_day = defaultdict(set)
    by_window = defaultdict(set)
    for chunk, *_ in candidates:
        for m in chunk:
            words = re.findall(r"[^\W\d_]+", m.text.casefold())
            for phrase in zip(words, words[1:], words[2:]):
                if len(_distinctive(phrase)) >= 2:
                    by_window[chunk[0].guid].add(phrase)
                    by_day[m.dt.date()].add(phrase)
    counts = Counter(p for group in by_day.values() for p in sorted(group))
    recurring = {p for p, n in counts.most_common(5) if n >= 2}
    result = []
    months = set()
    remaining = 2000
    modes = ["reactions", "late", "callback", "callback"] + ["turns"] * 8
    for ix in range(len(candidates)):
        mode = modes[ix] if ix < len(modes) else "tail"
        if ix == len(modes):
            candidates.sort(key=lambda c: (c[2] > 0, c[2] + c[4], len(c[0])))
        if not candidates or not remaining:
            break

        def score(item):
            chunk, focus, turns, late, hits = item
            special = {
                "reactions": hits,
                "late": late,
                "callback": len(recurring & by_window[chunk[0].guid]),
            }.get(mode, 0)
            return (
                bool(turns),
                special,
                chunk[focus].dt.month not in months,
                turns + min(20, hits),
                len(chunk),
            )

        if mode == "tail":
            chosen = candidates.pop()
        else:
            chosen = max(candidates, key=score)
            candidates.remove(chosen)
        chunk, focus, _, _, _ = chosen
        months.add(chunk[focus].dt.month)
        if len(chunk) > remaining:
            start = max(0, min(focus - remaining // 2, len(chunk) - remaining))
            chunk = chunk[start : start + remaining]
            focus -= start
        remaining -= len(chunk)
        result.append(
            dict(
                focus=focus,
                rows=[
                    [
                        m.guid,
                        m.dt.strftime("%m-%d %H:%M"),
                        m.who == ME,
                        reactions.get(m.guid, [])[:8],
                    ]
                    for m in chunk
                ],
            )
        )
    return result
