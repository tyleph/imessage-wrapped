from backend.app.analytics import top_vocabulary
from backend.app.importers import ME, Msg


def vocabulary(*texts):
    return top_vocabulary([
        Msg(1700000000 + i * 86400, ME, text, str(i))
        for i, text in enumerate(texts)
    ])


def test_filters_noise_and_respects_boundaries():
    noise = "i and a you. https://example.com/taco a@b.com 123"
    assert vocabulary(noise, noise, "pizza pizza pizza") == []
    assert vocabulary("Coffee! tea", "coffee 😎 tea") == [("coffee", 2), ("tea", 2)]
    assert top_vocabulary([Msg(1700000000, ME, "pizza", str(i)) for i in range(4)]) == []


def test_preserves_expressions_and_counts_messages():
    assert vocabulary("ON MY WAY!", "on my way", "on my way. on my way") == [
        ("on my way", 3)
    ]
    assert vocabulary("hot or cold", "HOT OR COLD", "hot", "hot") == [
        ("hot", 4), ("hot or cold", 2)
    ]
    assert vocabulary("iced oat latte", "iced oat latte") == [("iced oat latte", 2)]
