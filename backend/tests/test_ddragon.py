import pytest

from app import ddragon


@pytest.mark.parametrize(("tags", "role"), [
    (["Marksman"], "ADC"),
    (["Support"], "Support"),
    (["Tank"], "Top"),
    (["Fighter"], "Top"),
    (["Mage"], "Mid"),
    (["Assassin"], "Mid"),
])
def test_estimate_guesses_role_from_data_dragon_tags(tags, role):
    champion = {"info": {"attack": 5, "magic": 5, "defense": 5}, "tags": tags}

    assert ddragon.estimate(champion)[-1] == role


def test_fetch_meta_includes_guessed_role(monkeypatch):
    responses = iter((
        ["1.0"],
        {"data": {"Example": {"info": {"attack": 5, "magic": 5, "defense": 5}, "tags": ["Marksman"]}}},
    ))
    monkeypatch.setattr(ddragon, "_get", lambda _url: next(responses))

    assert ddragon.fetch_meta()["Example"][-1] == "ADC"