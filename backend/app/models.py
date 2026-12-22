from collections import Counter, defaultdict
from datetime import datetime
from calendar import month_abbr, day_abbr
import time, re, secrets
from .analytics import (
    first_replies,
    friendship_windows,
    peak_periods,
    personality,
    behavior,
    role_scores,
    ME,
    stats,
    moment,
    delay,
    duration,
    streak,
    EMOJI,
)


def build(year, source):
    labels, names, ms, d, g, rx = source
    if not ms:
        raise ValueError("empty")
    refs = {}

    def clip(rows):
        key = secrets.token_hex(10)
        refs[key] = [
            [m.guid, labels[m.who], m.dt.strftime("%H:%M:%S"), m.who == ME]
            for m in rows
        ]
        return key

    def rank(chats):
        return sorted(chats, key=lambda k: -len(chats[k]))

    def sent(v):
        return sum(m.who == ME for m in v)

    mine = [m for m in ms if m.who == ME]
    candidates = []

    def analyze(v, name, group):
        evidence, events = behavior(v, rx, group)
        result = []
        for score, focus, kind, reason, rows in events:
            item = dict(
                id=clip(rows),
                focus=focus,
                kind=kind,
                reason=reason,
                date=rows[focus].dt.strftime("%b %d · %I:%M %p"),
                chat=name,
            )
            result.append(item)
            candidates.append((score, item))
        if not group:
            records = [
                dict(
                    id=clip(window),
                    focus=focus,
                    kind=kind,
                    reason=f"{count:,} {unit} in a 10-minute window",
                    date=window[focus].dt.strftime("%b %d · %I:%M %p"),
                    chat=name,
                )
                for kind, count, unit, window, focus in peak_periods(v, rx)
                if kind in ("Emoji overload", "Reaction frenzy")
            ]
            result = records + result
        return evidence, result

    samples = []
    friends = []
    for k in rank(d)[:20]:
        v = d[k]
        samples.append(friendship_windows(v, rx))
        starts, _, dbl, replies = stats(v)
        rate, mins, selected = moment(v)
        friends.append(
            dict(
                name=labels[k],
                monthly=[sum(m.dt.month == i for m in v) for i in range(1, 13)],
                moments=analyze(v, labels[k], False)[1],
                count=len(v),
                sent=sent(v),
                streak=streak(v),
                starts=f"{starts[ME]} / {sum(starts.values())}",
                firstReply=delay(list(first_replies(v))),
                reply=delay(replies[ME]),
                their=delay([x for w, a in replies.items() if w != ME for x in a]),
                doubles=dbl[ME],
                night=sum(m.dt.hour < 5 for m in v),
                gap=duration(max((b.t - a.t for a, b in zip(v, v[1:])), default=0)),
                peak=dict(
                    id=clip(selected),
                    count=len(selected),
                    minutes=mins,
                    rate=rate,
                    date=selected[0].dt.strftime("%b %d · %I:%M %p"),
                ),
            )
        )
    groups = []
    titles = {
        k: names[k]
        or " + ".join(
            labels[a]
            for a, _ in Counter(m.who for m in v if m.who != ME).most_common(3)
        )
        or "Untitled"
        for k, v in g.items()
    }
    for k in rank(g)[:20]:
        v = g[k]
        starts, ghost, _, _ = stats(v)
        total = Counter(m.who for m in v)
        laughs = Counter()
        evidence, moments = analyze(v, titles[k], True)
        scores = role_scores(total, evidence)
        for m in v:
            laughs[m.who] += rx.get(m.guid, []).count("laugh")
        members = []
        for w, n in total.most_common():
            roles = [
                name
                for name, c in [
                    ("Headliner", total),
                    ("Laugh leader", laughs),
                    ("Most starts", starts),
                    ("Most ghosted", ghost),
                ]
                if c[w] and c[w] == max(c.values())
            ]
            members.append(
                dict(
                    name=labels[w],
                    count=n,
                    roles=roles,
                    traits=scores[w][:3],
                    laughs=laughs[w],
                    starts=starts[w],
                    ghost=ghost[w],
                )
            )
        highlights = [
            dict(label=f"{len(rx[m.guid])} reactions", id=clip([m]))
            for m in sorted(
                (m for m in v if rx.get(m.guid)), key=lambda m: -len(rx[m.guid])
            )[:3]
        ]
        groups.append(
            dict(
                name=titles[k],
                moments=moments,
                count=len(v),
                members=members,
                highlights=highlights,
            )
        )
    dest = {m.guid: "DM · " + labels[k] for k, v in d.items() for m in v}
    dest.update(
        {
            m.guid: f"Group {i} · " + titles[k]
            for i, k in enumerate(rank(g), 1)
            for m in g[k]
        }
    )
    days = defaultdict(Counter)
    cells = [Counter() for _ in range(168)]
    phrases, emoji, hours = Counter(), Counter(), Counter()
    for m in mine:
        name = dest.get(m.guid, "Unassigned")
        days[m.dt.date()][name] += 1
        hours[m.dt.hour] += 1
        cells[m.dt.weekday() * 24 + m.dt.hour][name] += 1
        text = re.sub(r"https?://\S+|\S+@\S+", "", m.text.lower())
        emoji.update(EMOJI.findall(text))
        tokens = re.findall(r"[^\W\d_]+(?:['’][^\W\d_]+)?", text)
        phrases.update(" ".join(p) for p in zip(tokens, tokens[1:], tokens[2:]))
    day = max(days, key=lambda day: sum(days[day].values()), default=None)
    months = []
    for i in range(1, 13):
        counts = Counter({k: sum(m.dt.month == i for m in v) for k, v in d.items()})
        months.append(
            dict(
                name=month_abbr[i],
                count=sum(m.dt.month == i for m in ms),
                top=[[labels[k], n] for k, n in counts.most_common(5) if n],
            )
        )
    doubles = sum(stats(v)[2][ME] for v in [*d.values(), *g.values()])
    quick = [x for v in d.values() for x in stats(v)[3][ME]]
    late = sum(m.dt.hour < 5 for m in mine)
    first = [gap for v in d.values() for gap in first_replies(v)]
    traits = personality(mine, first, doubles, late, d)
    title = traits[0]["name"] if traits else "Quiet observer"
    featured = []
    chats, kinds = Counter(), Counter()
    # Reserve a slot for each record before ranking the shorter clips.
    records = {}
    for chats_by_id, display in [(d, labels), (g, titles)]:
        for k, rows in chats_by_id.items():
            for kind, count, unit, window, focus in peak_periods(rows, rx):
                if kind not in records or count > records[kind][0]:
                    records[kind] = (count, unit, window, focus, display[k])
    for kind in ("After midnight", "Reaction frenzy", "Emoji overload"):
        if kind not in records:
            continue
        count, unit, window, focus, name = records[kind]
        featured.append(
            dict(
                id=clip(window),
                focus=focus,
                kind=kind,
                reason=f"{count:,} {unit} in a 10-minute window",
                date=window[0].dt.strftime("%b %d · %I:%M %p"),
                chat=name,
            )
        )
        chats[name] += 1
    for _, item in sorted(candidates, key=lambda x: -x[0]):
        if chats[item["chat"]] >= 2 or kinds[item["kind"]] >= 3:
            continue
        chats[item["chat"]] += 1
        kinds[item["kind"]] += 1
        featured.append(item)
        if len(featured) == 10:
            break
    # Match using local message IDs. Two contacts may have the same display name.
    slots = {m.guid: i for i, k in enumerate(rank(d)[:20]) for m in d[k]}
    for highlight in featured:
        focal = refs[highlight["id"]][highlight["focus"]][0]
        if focal in slots:
            highlight["friendSlot"] = slots[focal]
    data = dict(
        id=secrets.token_hex(12),
        year=year,
        updated=datetime.now().strftime("%b %d · %H:%M"),
        zone=str(time.tzname),
        coverage=f"{ms[0].dt:%b %d} – {ms[-1].dt:%b %d}",
        count=len(ms),
        sent=len(mine),
        friends=friends,
        conversationSamples=True,
        sampleLimit=2000,
        groups=groups,
        months=months,
        days=len(days),
        day=day.strftime("%B %d") if day else "",
        recipients=days[day].most_common() if day else [],
        cells=[dict(n=sum(c.values()), top=c.most_common(3)) for c in cells],
        emoji=emoji.most_common(10),
        phrases=phrases.most_common(10),
        late=late,
        doubles=doubles,
        title=title,
        traits=traits,
        moments=featured,
        firstReply=delay(first),
        reply=delay(quick),
        hour=hours.most_common(1),
        direct=sum(map(len, d.values())),
        group=sum(map(len, g.values())),
    )
    return dict(version=6, data=data, refs=refs, samples=samples)
