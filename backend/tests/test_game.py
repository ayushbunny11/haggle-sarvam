"""Checks the price rules, and that replies stick to them."""

import pytest
from fastapi.testclient import TestClient

from app.game import FREE_LINES, MAX_TURNS, Rating, Round
from app import main
from app.limits import REQUESTS_PER_ROUND, DailyLimit
from app.main import MARKET, app
from app.sarvam import checked, spoken
from app.standin import judge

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
    assert game.play("line", GOOD).outcome == "lowest"


HELP = Rating(needs_help=True, clear=False)


@pytest.mark.parametrize("stuck", [HELP, Rating(clear=False)])
def test_being_stuck_never_raises_the_price_and_is_free_at_first(game, stuck):
    for n in range(FREE_LINES):
        game.play("how much, anna?", stuck)
    assert game.turns_used == 0
    game.play("how much, anna?", stuck)
    assert game.turns_used == 1
    assert game.price == game.item["opening"]


def test_a_beginner_is_taught_a_line():
    client = TestClient(app)
    started = client.post("/api/rounds", json={"item_id": "mangoes"}).json()
    after = client.post(f"/api/rounds/{started['id']}/turns", json={"text": "I don't know Tamil"}).json()
    assert after["turn"] == 0 and after["price"] == 200
    assert after["turns"][0]["teach"]["say"]


def test_rude_lines_raise_the_price(game):
    game.play("bad", Rating(rude=True))
    assert game.price > game.item["opening"]


def test_repeating_a_line_earns_nothing(game):
    game.play("Konjam korachu kudunga!", GOOD)
    price = game.price
    assert game.play("konjam korachu kudunga", GOOD).outcome == "repeated"
    assert game.price == price


def test_accepting_closes_at_the_current_price(game):
    game.play("line", GOOD)
    price = game.price
    assert game.play("sari", Rating(accepts=True)).outcome == "deal"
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
    for hint in MARKET["hints"][:MAX_TURNS]:
        rating, offer, _ = judge(hint[script], game)
        game.play(hint[script], rating, offer)
    game.accept()
    assert game.won


def test_a_lowball_earns_nothing(game):
    turn = game.play("too low", GOOD, game.item["floor"] - 1)
    assert (turn.outcome, turn.change) == ("lowball", 0)


def test_a_fair_offer_lowers_the_price_but_not_below_it(game):
    offer = game.item["target"]
    for n in range(MAX_TURNS):
        turn = game.play(f"offer {n}", GOOD, offer)
        assert game.price >= offer
        if turn.outcome == "deal":
            break
    assert game.price == offer and game.won


def test_offering_the_asking_price_or_more_is_a_deal(game):
    assert game.play("fine", GOOD, game.price * 2).outcome == "deal"
    assert game.price == game.item["opening"]


def test_saying_deal_with_a_lower_offer_does_not_accept_the_asking_price(game):
    turn = game.play("deal at this?", Rating(accepts=True), game.item["floor"])
    assert turn.outcome != "deal"


def test_a_rude_offer_is_still_rude(game):
    assert game.play("rude", Rating(rude=True), game.price).outcome == "rude"


def line(tamil="சரி, 175 ரூபா", say="Sari, 175 ruba", meaning="All right, 175 rupees"):
    return {"tamil": tamil, "say": say, "meaning": meaning}


def test_replies_must_quote_the_real_price():
    assert checked(line(), 175) == line()
    with pytest.raises(ValueError):
        checked(line(), 150)


def test_replies_may_repeat_the_offer_but_no_other_price():
    shocked = line("50? 175 ரூபா", "50? 175 ruba", "50? 175 rupees")
    assert checked(shocked, 175, 50)
    with pytest.raises(ValueError):
        checked(shocked, 175)


def test_replies_may_say_one_kilo():
    assert checked(line("1 கிலோவுக்கு 175 ரூபா", "1 kilovukku 175 ruba", "1 kg is 175 rupees"), 175)
    with pytest.raises(ValueError):
        checked(line("1 ரூபா, 175 ரூபா", "1 ruba, 175 ruba", "1 rupee, 175 rupees"), 175)


@pytest.mark.parametrize(
    ("text", "said"),
    [
        ("1 kilo 150", "one kilo one fifty"),
        ("205", "two hundred five"),
        ("90", "ninety"),
        ("1,480 ரூபா", "one thousand four eighty ரூபா"),
        ("3000", "three thousand"),
    ],
)
def test_numbers_are_spoken_in_english(text, said):
    assert spoken(text) == said


def test_replies_must_use_the_right_scripts():
    with pytest.raises(ValueError):
        checked(line(say="சரி, 175"), 175)


def test_the_page_never_learns_the_floor():
    client = TestClient(app)
    assert "floor" not in client.get("/api/market").text


def test_each_visitor_and_each_day_has_a_limit():
    limit = DailyLimit(per_visitor=2, per_day=3)
    assert limit.use("a") is None and limit.use("a") is None
    assert "your 2 rounds" in limit.use("a")
    assert limit.use("b") is None
    assert "sold out" in limit.use("c")
    limit.today = lambda: "tomorrow"
    assert limit.use("a") is None


def test_over_the_limit_no_round_starts(monkeypatch):
    monkeypatch.setattr(main, "VOICE", True)
    monkeypatch.setattr(main, "limit", DailyLimit(per_visitor=1, per_day=9))
    client = TestClient(app)
    assert client.post("/api/rounds", json={"item_id": "pot"}).status_code == 200
    assert client.post("/api/rounds", json={"item_id": "pot"}).status_code == 429


def test_one_round_cannot_be_used_forever():
    game = Round(MARKET["items"][0])
    for _ in range(REQUESTS_PER_ROUND):
        main.spend(game)
    with pytest.raises(main.HTTPException):
        main.spend(game)
