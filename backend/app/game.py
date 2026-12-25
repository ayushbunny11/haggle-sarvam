"""Price rules, turns, and win or lose. Never calls the AI."""

from dataclasses import dataclass, field

MAX_TURNS = 6
# Each is a share of the gap between the opening price and the floor.
BEST_DROP = 0.24
RUDE_RISE = 0.10
UNCLEAR_RISE = 0.05
# Even perfect manners only earn this much of the drop in plain English.
ENGLISH_SHARE = 0.2
CEILING = 1.1


@dataclass
class Rating:
    """How one spoken line did. Scores run from 0 to 1."""

    politeness: float = 0
    tactic: float = 0
    tamil: float = 0
    clear: bool = True
    rude: bool = False
    accepts: bool = False


@dataclass
class Round:
    item: dict
    price: int = 0
    status: str = "open"  # open, final_offer, deal or walked
    lines: list[str] = field(default_factory=list)
    replies: list[dict] = field(default_factory=list)

    def __post_init__(self):
        self.price = self.item["opening"]

    @property
    def turns_left(self):
        return MAX_TURNS - len(self.lines)

    @property
    def over(self):
        return self.status in ("deal", "walked")

    @property
    def won(self):
        return self.status == "deal" and self.price <= self.item["target"]

    @property
    def saved(self):
        return self.item["opening"] - self.price if self.status == "deal" else 0

    def play(self, line, rating):
        """Apply one line and say what happened to the price."""
        if self.status != "open":
            raise ValueError("This round is not taking more lines.")
        repeated = _plain(line) in map(_plain, self.lines)
        self.lines.append(line)

        if rating.accepts and rating.clear and not rating.rude:
            self.status = "deal"
            return "deal"

        before = self.price
        change = 0 if repeated and not rating.rude else _change(rating)
        self._move(change)
        if self.turns_left == 0:
            self.status = "final_offer"

        if rating.rude:
            return "rude"
        if repeated:
            return "repeated"
        if not rating.clear:
            return "unclear"
        if self.price < before:
            return "lower"
        return "lowest" if self.price == self.item["floor"] else "same"

    def accept(self):
        if self.over:
            raise ValueError("This round is over.")
        self.status = "deal"

    def walk_away(self):
        if self.over:
            raise ValueError("This round is over.")
        self.status = "walked"

    def _move(self, change):
        opening, floor, step = (self.item[k] for k in ("opening", "floor", "step"))
        price = self.price + change * (opening - floor)
        price = round(price / step) * step
        self.price = max(floor, min(price, round(opening * CEILING)))


def _change(rating):
    if rating.rude:
        return RUDE_RISE
    if not rating.clear:
        return UNCLEAR_RISE
    skill = (_score(rating.politeness) + _score(rating.tactic)) / 2
    language = ENGLISH_SHARE + (1 - ENGLISH_SHARE) * _score(rating.tamil)
    return -BEST_DROP * skill * language


def _score(value):
    return max(0.0, min(1.0, value))


def _plain(line):
    # Drops punctuation but keeps Tamil vowel signs, which isalnum() rejects.
    return " ".join("".join(c for c in line.casefold() if c not in ".,!?;:'\"").split())
