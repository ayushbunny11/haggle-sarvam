"""Checks the price rules in app/game.py."""

import pytest

from app.game import MAX_TURNS, Rating, Round
from app.main import MARKET
from app.sarvam import checked
from app.standin import rate

GOOD = Rating(politeness=1, tactic=1, tamil=1)
ENGLISH = Rating(politeness=1, tactic=1, tamil=0)


@pytest.fixture(params=MARKET["items"], ids=lambda i: i["id"])
def game(request):
    return Round(request.param)


def play_all(game, rating):
    for n in range(MAX_TURNS):
        game.play(f"line {n}", rating)


def test_good_tamil_wins(game):
    play_all(game, GOOD)
    assert game.status == "final_offer"
    game.accept()
    assert game.won
    assert game.saved == game.item["opening"] - game.price


def test_plain_english_gets_a_poor_deal(game):
    play_all(game, ENGLISH)
    assert game.item["target"] < game.price < game.item["opening"]


def test_price_stays_above_the_floor(game):
    play_all(game, Rating(politeness=99, tactic=99, tamil=99))
    assert game.price == game.item["floor"]


def test_says_so_at_the_lowest_price(game):
    game.price = game.item["floor"]
    assert game.play("line", GOOD) == "lowest"


@pytest.mark.parametrize("bad", [Rating(rude=True), Rating(clear=False)])
def test_rude_or_unclear_lines_raise_the_price(game, bad):
    game.play("bad", bad)
    assert game.price > game.item["opening"]


def test_repeating_a_line_earns_nothing(game):
    game.play("Konjam korachu kudunga!", GOOD)
    price = game.price
    assert game.play("konjam korachu kudunga", GOOD) == "repeated"
    assert game.price == price


def test_accepting_closes_at_the_current_price(game):
    game.play("line", GOOD)
    price = game.price
    assert game.play("sari", Rating(accepts=True)) == "deal"
    assert game.price == price


def test_no_lines_after_the_last_turn(game):
    play_all(game, GOOD)
    with pytest.raises(ValueError):
        game.play("one more", GOOD)


def test_walking_away_saves_nothing(game):
    game.play("line", GOOD)
    game.walk_away()
    assert not game.won and game.saved == 0


@pytest.mark.parametrize("script", ["say", "tamil"])
def test_reading_the_hints_wins(game, script):
    for hint in MARKET["hints"]:
        game.play(hint[script], rate(hint[script]))
    game.accept()
    assert game.won


def test_replies_must_quote_the_real_price():
    good = '{"tamil": "சரி, 175 ரூபாய்", "say": "Sari, 175 rubaai", "meaning": "All right, 175 rupees"}'
    assert checked(good, 175)["meaning"] == "All right, 175 rupees"
    with pytest.raises(ValueError):
        checked(good, 150)
