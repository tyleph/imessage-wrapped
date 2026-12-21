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
