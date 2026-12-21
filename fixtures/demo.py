from backend.app.importers import Msg, ME
from datetime import datetime
from collections import defaultdict
from random import Random


def sample(year):
    rng = Random(18)
    labels = {
        ME: "You",
        **{
            str(i): name
            for i, name in enumerate(
                ["Sam", "Maya", "Leo", "Ollie", "Jo", "Avery", "Alice", "Max"]
            )
        },
    }
    titles = {1: "Supper club", 2: "Weekend crew", 3: "Trivia night"}
    d, g, rx = defaultdict(list), defaultdict(list), defaultdict(list)
    rows = []
    texts = [
        "one more song 🎧",
        "is cereal soup?",
        "on my way 🏃",
        "that is wild 😂",
        "please go to sleep",
        "hot or cold?",
        "what about brunch?",
        "see you soon 💜",
    ]
    for i in range(320):
        t = datetime(
            year, rng.randint(1, 12), rng.randint(1, 28), rng.randrange(24)
        ).timestamp()
        group = i % 3 == 0
        key = rng.choice(list(titles)) if group else str(int(rng.random() ** 2 * 8))
        for j in range(rng.randrange(4, 40)):
            t += rng.randrange(3, 60)
            who = ME if rng.random() < 0.45 else str(rng.randrange(5)) if group else key
            m = Msg(t, who, rng.choice(texts), str(len(rows)))
            rows.append(m)
            (g if group else d)[key].append(m)
            if group and rng.random() < 0.35:
                rx[m.guid] = [
                    rng.choice(["laugh", "love", "question", "dislike"])
                ] * rng.randrange(1, 4)
    for v in [rows, *d.values(), *g.values()]:
        v.sort(key=lambda m: m.t)
    return labels, titles, rows, d, g, rx
